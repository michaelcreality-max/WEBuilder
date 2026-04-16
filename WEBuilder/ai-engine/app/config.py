from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


def _int_env(name: str, default: int) -> int:
    return int(os.getenv(name, str(default)))


def _float_env(name: str, default: float) -> float:
    return float(os.getenv(name, str(default)))


@dataclass(frozen=True)
class Settings:
    host: str = os.getenv("AI_ENGINE_HOST", "0.0.0.0")
    port: int = _int_env("AI_ENGINE_PORT", 8000)
    instance_role: str = os.getenv("AI_INSTANCE_ROLE", "primary")
    model_dir: Path = Path(os.getenv("AI_MODEL_DIR", "./storage/checkpoints")).resolve()
    runs_dir: Path = Path(os.getenv("AI_RUNS_DIR", "./storage/runs")).resolve()
    device: str = os.getenv("AI_DEVICE", "auto")
    default_max_sections: int = _int_env("AI_DEFAULT_MAX_SECTIONS", 6)
    default_reasoning_steps: int = _int_env("AI_DEFAULT_REASONING_STEPS", 3)
    default_self_correction_steps: int = _int_env("AI_DEFAULT_SELF_CORRECTION_STEPS", 2)
    stream_chunk_size: int = _int_env("AI_STREAM_CHUNK_SIZE", 48)
    random_seed: int = _int_env("AI_RANDOM_SEED", 42)
    train_batch_size: int = _int_env("AI_TRAIN_BATCH_SIZE", 8)
    train_epochs: int = _int_env("AI_TRAIN_EPOCHS", 3)
    train_learning_rate: float = _float_env("AI_TRAIN_LEARNING_RATE", 3e-4)
    train_weight_decay: float = _float_env("AI_TRAIN_WEIGHT_DECAY", 1e-2)
    train_sequence_length: int = _int_env("AI_TRAIN_SEQUENCE_LENGTH", 256)
    train_log_interval: int = _int_env("AI_TRAIN_LOG_INTERVAL", 10)
    train_val_interval: int = _int_env("AI_TRAIN_VAL_INTERVAL", 50)
    train_grad_clip: float = _float_env("AI_TRAIN_GRAD_CLIP", 1.0)
    train_warmup_steps: int = _int_env("AI_TRAIN_WARMUP_STEPS", 60)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.model_dir.mkdir(parents=True, exist_ok=True)
    settings.runs_dir.mkdir(parents=True, exist_ok=True)
    return settings
