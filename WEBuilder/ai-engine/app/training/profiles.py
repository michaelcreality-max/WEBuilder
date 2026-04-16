from __future__ import annotations

from dataclasses import dataclass, asdict

from app.schemas import GenerationMode


@dataclass(frozen=True)
class ModeProfile:
    mode: GenerationMode
    label: str
    inference_focus: str
    training_focus: tuple[str, ...]
    evaluation_focus: tuple[str, ...]
    target_sections: int
    reasoning_steps: int
    self_correction_steps: int
    default_epochs: int
    default_batch_size: int
    default_learning_rate: float
    default_weight_decay: float
    default_grad_clip: float
    default_warmup_steps: int

    def to_dict(self) -> dict:
        payload = asdict(self)
        payload["mode"] = self.mode.value
        return payload


MODE_PROFILES: dict[GenerationMode, ModeProfile] = {
    GenerationMode.AGENTIC: ModeProfile(
        mode=GenerationMode.AGENTIC,
        label="Agentic",
        inference_focus="Multi-agent website planning with validation and self-correction.",
        training_focus=(
            "layout delegation",
            "style coordination",
            "logic composition",
            "validation pass orchestration",
            "self-healing planning traces",
        ),
        evaluation_focus=(
            "agent trace completeness",
            "required section coverage",
            "conversion path continuity",
            "validation diagnostics",
        ),
        target_sections=7,
        reasoning_steps=4,
        self_correction_steps=3,
        default_epochs=4,
        default_batch_size=6,
        default_learning_rate=2.5e-4,
        default_weight_decay=1.0e-2,
        default_grad_clip=1.0,
        default_warmup_steps=80,
    ),
    GenerationMode.REGULAR: ModeProfile(
        mode=GenerationMode.REGULAR,
        label="Regular",
        inference_focus="Correctness-first generation with edge-case reasoning and repair loops.",
        training_focus=(
            "long-form reasoning",
            "semantic HTML correctness",
            "responsive layout safety",
            "self critique and rewrite",
            "deployment readiness",
        ),
        evaluation_focus=(
            "syntax validity",
            "responsive behavior",
            "CTA clarity",
            "trust and pricing coverage",
        ),
        target_sections=6,
        reasoning_steps=3,
        self_correction_steps=2,
        default_epochs=3,
        default_batch_size=8,
        default_learning_rate=3.0e-4,
        default_weight_decay=1.0e-2,
        default_grad_clip=0.9,
        default_warmup_steps=60,
    ),
    GenerationMode.EFFICIENCY: ModeProfile(
        mode=GenerationMode.EFFICIENCY,
        label="Efficiency",
        inference_focus="Fastest delivery with compact reasoning and critical-path validation.",
        training_focus=(
            "short planning traces",
            "compact code outputs",
            "critical CTA preservation",
            "fast repair decisions",
            "latency-friendly section compression",
        ),
        evaluation_focus=(
            "compactness",
            "critical section presence",
            "responsive CSS",
            "minimal diagnostics",
        ),
        target_sections=5,
        reasoning_steps=1,
        self_correction_steps=1,
        default_epochs=2,
        default_batch_size=10,
        default_learning_rate=4.0e-4,
        default_weight_decay=8.0e-3,
        default_grad_clip=0.8,
        default_warmup_steps=30,
    ),
}


def get_mode_profile(mode: GenerationMode) -> ModeProfile:
    return MODE_PROFILES[mode]


def list_mode_profiles() -> list[dict]:
    return [MODE_PROFILES[mode].to_dict() for mode in GenerationMode]
