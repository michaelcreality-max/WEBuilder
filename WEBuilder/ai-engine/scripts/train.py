from __future__ import annotations

import argparse
import json
import math
from datetime import UTC, datetime
from pathlib import Path

import torch
from rich.console import Console
from rich.table import Table
from torch import nn
from torch.optim import AdamW
from torch.optim.lr_scheduler import LambdaLR
from torch.utils.data import DataLoader, Dataset
from torch.utils.tensorboard import SummaryWriter

from app.config import get_settings
from app.models.backbones import HybridMambaTransformer, OptimizedTransformerCore, build_efficiency_core
from app.schemas import GenerationMode, SiteSpec, TrainingMetric
from app.services.evaluator import evaluate_site_output
from app.tokenizer import HashedTokenizer
from app.training.profiles import get_mode_profile

try:
    import pynvml  # type: ignore
except Exception:  # pragma: no cover
    pynvml = None


console = Console()


class JsonlLanguageDataset(Dataset):
    def __init__(self, dataset_path: Path, tokenizer: HashedTokenizer, seq_len: int) -> None:
        if not dataset_path.exists():
            raise FileNotFoundError(f"Dataset not found: {dataset_path}")
        self.rows = [json.loads(line) for line in dataset_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.tokenizer = tokenizer
        self.seq_len = seq_len

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, index: int) -> dict[str, torch.Tensor]:
        row = self.rows[index]
        source = " ".join(
            filter(
                None,
                [
                    row.get("prompt", ""),
                    row.get("target", ""),
                    row.get("html", ""),
                    row.get("css", ""),
                    row.get("js", ""),
                ],
            )
        )
        tokens = self.tokenizer.encode(source, max_length=self.seq_len)
        return {"input_ids": tokens[:-1], "labels": tokens[1:]}


def collate(batch: list[dict[str, torch.Tensor]]) -> dict[str, torch.Tensor]:
    input_ids = torch.stack([item["input_ids"] for item in batch])
    labels = torch.stack([item["labels"] for item in batch])
    return {"input_ids": input_ids, "labels": labels}


def build_model(mode: GenerationMode, vocab_size: int):
    if mode == GenerationMode.AGENTIC:
        return HybridMambaTransformer(vocab_size=vocab_size)
    if mode == GenerationMode.EFFICIENCY:
        base = OptimizedTransformerCore(vocab_size=vocab_size)
        return build_efficiency_core(base)
    return OptimizedTransformerCore(vocab_size=vocab_size)


def gpu_stats() -> tuple[float, float]:
    if pynvml is None:
        return 0.0, 0.0
    try:
        pynvml.nvmlInit()
        handle = pynvml.nvmlDeviceGetHandleByIndex(0)
        memory_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
        utilization = pynvml.nvmlDeviceGetUtilizationRates(handle)
        return round(memory_info.used / (1024 * 1024), 2), float(utilization.gpu)
    except Exception:
        return 0.0, 0.0


def evaluate(model: nn.Module, loader: DataLoader, device: torch.device) -> tuple[float, float]:
    model.eval()
    criterion = nn.CrossEntropyLoss(ignore_index=0)
    total_loss = 0.0
    total_correct = 0.0
    total_tokens = 0.0
    with torch.no_grad():
        for batch in loader:
            input_ids = batch["input_ids"].to(device)
            labels = batch["labels"].to(device)
            logits = model(input_ids)
            loss = criterion(logits.reshape(-1, logits.size(-1)), labels.reshape(-1))
            total_loss += loss.item()
            preds = logits.argmax(dim=-1)
            mask = labels != 0
            total_correct += (preds[mask] == labels[mask]).sum().item()
            total_tokens += mask.sum().item()
    avg_loss = total_loss / max(1, len(loader))
    accuracy = total_correct / max(1.0, total_tokens)
    return avg_loss, accuracy


def append_metric(metrics_path: Path, metric: TrainingMetric) -> None:
    with metrics_path.open("a", encoding="utf-8") as handle:
        handle.write(metric.model_dump_json() + "\n")


def save_checkpoint(model: nn.Module, checkpoint_dir: Path, step: int, mode: GenerationMode) -> Path:
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_path = checkpoint_dir / f"{mode.value}-step-{step}.pt"
    torch.save({"model": model.state_dict(), "step": step, "mode": mode.value}, checkpoint_path)
    return checkpoint_path


def render_status(step: int, train_loss: float, val_loss: float, accuracy: float, gpu_memory_mb: float, gpu_utilization: float) -> None:
    table = Table(title="WEBuilder Training Status")
    table.add_column("Step")
    table.add_column("Train Loss")
    table.add_column("Val Loss")
    table.add_column("Accuracy")
    table.add_column("GPU MB")
    table.add_column("GPU %")
    table.add_row(str(step), f"{train_loss:.4f}", f"{val_loss:.4f}", f"{accuracy:.4f}", f"{gpu_memory_mb:.1f}", f"{gpu_utilization:.1f}")
    console.clear()
    console.print(table)


def evaluate_website_outputs(rows: list[dict], mode: GenerationMode, sample_size: int = 8) -> tuple[float, float, float]:
    samples = rows[:sample_size]
    if not samples:
        return 0.0, 0.0, 0.0
    website_scores: list[float] = []
    conversion_scores: list[float] = []
    compliance_scores: list[float] = []
    for row in samples:
        if "spec" not in row:
            continue
        spec = SiteSpec.model_validate(row["spec"])
        files = {
            "index.html": row.get("html", ""),
            "styles.css": row.get("css", ""),
            "script.js": row.get("js", ""),
        }
        evaluation = evaluate_site_output(files, spec, mode)
        website_scores.append(evaluation["website_quality"])
        conversion_scores.append(evaluation["conversion_score"])
        compliance_scores.append(evaluation["compliance_score"])
    if not website_scores:
        return 0.0, 0.0, 0.0
    return (
        sum(website_scores) / len(website_scores),
        sum(conversion_scores) / len(conversion_scores),
        sum(compliance_scores) / len(compliance_scores),
    )


def build_scheduler(optimizer: AdamW, total_steps: int, warmup_steps: int) -> LambdaLR:
    def lr_lambda(step: int) -> float:
        if total_steps <= 1:
            return 1.0
        if step < warmup_steps:
            return max(1e-3, float(step + 1) / max(1, warmup_steps))
        progress = (step - warmup_steps) / max(1, total_steps - warmup_steps)
        return 0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * min(progress, 1.0)))

    return LambdaLR(optimizer, lr_lambda=lr_lambda)


def main() -> None:
    parser = argparse.ArgumentParser(description="Train WEBuilder local backbones from scratch.")
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--val-dataset", required=True, type=Path)
    parser.add_argument("--mode", choices=[mode.value for mode in GenerationMode], default=GenerationMode.REGULAR.value)
    parser.add_argument("--epochs", type=int, default=None)
    parser.add_argument("--batch-size", type=int, default=None)
    parser.add_argument("--learning-rate", type=float, default=None)
    parser.add_argument("--weight-decay", type=float, default=None)
    parser.add_argument("--seq-len", type=int, default=None)
    parser.add_argument("--device", default=get_settings().device)
    parser.add_argument("--checkpoint-dir", type=Path, default=get_settings().model_dir)
    parser.add_argument("--grad-clip", type=float, default=None)
    parser.add_argument("--warmup-steps", type=int, default=None)
    args = parser.parse_args()

    settings = get_settings()
    tokenizer = HashedTokenizer(vocab_size=4096)
    mode = GenerationMode(args.mode)
    profile = get_mode_profile(mode)
    device = torch.device("cuda" if args.device == "auto" and torch.cuda.is_available() else args.device)
    model = build_model(mode, vocab_size=tokenizer.vocab_size).to(device)
    epochs = args.epochs or profile.default_epochs or settings.train_epochs
    batch_size = args.batch_size or profile.default_batch_size or settings.train_batch_size
    learning_rate = args.learning_rate or profile.default_learning_rate or settings.train_learning_rate
    weight_decay = args.weight_decay or profile.default_weight_decay or settings.train_weight_decay
    seq_len = args.seq_len or settings.train_sequence_length
    grad_clip = args.grad_clip or profile.default_grad_clip or settings.train_grad_clip
    warmup_steps = args.warmup_steps or profile.default_warmup_steps or settings.train_warmup_steps

    train_dataset = JsonlLanguageDataset(args.dataset, tokenizer, seq_len)
    val_dataset = JsonlLanguageDataset(args.val_dataset, tokenizer, seq_len)
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, collate_fn=collate)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False, collate_fn=collate)

    optimizer = AdamW(model.parameters(), lr=learning_rate, weight_decay=weight_decay)
    criterion = nn.CrossEntropyLoss(ignore_index=0)
    total_steps = max(1, len(train_loader) * epochs)
    scheduler = build_scheduler(optimizer, total_steps=total_steps, warmup_steps=warmup_steps)

    run_name = f"{mode.value}-{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}"
    run_dir = settings.runs_dir / run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    metrics_path = run_dir / "metrics.jsonl"
    writer = SummaryWriter(log_dir=str(run_dir))
    (run_dir / "run.json").write_text(
        json.dumps(
            {
                "mode": mode.value,
                "profile": profile.to_dict(),
                "dataset": str(args.dataset),
                "val_dataset": str(args.val_dataset),
                "epochs": epochs,
                "batch_size": batch_size,
                "learning_rate": learning_rate,
                "weight_decay": weight_decay,
                "grad_clip": grad_clip,
                "warmup_steps": warmup_steps,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    global_step = 0
    for epoch in range(epochs):
        model.train()
        for batch in train_loader:
            global_step += 1
            input_ids = batch["input_ids"].to(device)
            labels = batch["labels"].to(device)
            logits = model(input_ids)
            loss = criterion(logits.reshape(-1, logits.size(-1)), labels.reshape(-1))
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), grad_clip)
            optimizer.step()
            scheduler.step()

            if global_step % settings.train_log_interval == 0:
                gpu_memory_mb, gpu_utilization = gpu_stats()
                writer.add_scalar("train/loss", loss.item(), global_step)
                writer.add_scalar("train/learning_rate", optimizer.param_groups[0]["lr"], global_step)
                metric = TrainingMetric(
                    step=global_step,
                    split="train",
                    loss=float(loss.item()),
                    accuracy=0.0,
                    learning_rate=float(optimizer.param_groups[0]["lr"]),
                    gpu_memory_mb=gpu_memory_mb,
                    gpu_utilization=gpu_utilization,
                    website_quality=0.0,
                    conversion_score=0.0,
                    compliance_score=0.0,
                )
                append_metric(metrics_path, metric)

            if global_step % settings.train_val_interval == 0:
                val_loss, val_accuracy = evaluate(model, val_loader, device)
                website_quality, conversion_score, compliance_score = evaluate_website_outputs(val_dataset.rows, mode)
                gpu_memory_mb, gpu_utilization = gpu_stats()
                writer.add_scalar("val/loss", val_loss, global_step)
                writer.add_scalar("val/accuracy", val_accuracy, global_step)
                writer.add_scalar("val/website_quality", website_quality, global_step)
                writer.add_scalar("val/conversion_score", conversion_score, global_step)
                writer.add_scalar("val/compliance_score", compliance_score, global_step)
                append_metric(
                    metrics_path,
                    TrainingMetric(
                        step=global_step,
                        split="val",
                        loss=val_loss,
                        accuracy=val_accuracy,
                        learning_rate=float(optimizer.param_groups[0]["lr"]),
                        gpu_memory_mb=gpu_memory_mb,
                        gpu_utilization=gpu_utilization,
                        website_quality=website_quality,
                        conversion_score=conversion_score,
                        compliance_score=compliance_score,
                    ),
                )
                render_status(global_step, float(loss.item()), val_loss, val_accuracy, gpu_memory_mb, gpu_utilization)
                save_checkpoint(model, args.checkpoint_dir, global_step, mode)

    save_checkpoint(model, args.checkpoint_dir, global_step, mode)
    writer.close()


if __name__ == "__main__":
    main()
