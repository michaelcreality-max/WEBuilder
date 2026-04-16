from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path

from app.schemas import GenerationMode
from app.services.renderer import render_site
from app.services.specs import build_site_spec
from app.training.profiles import get_mode_profile


SITE_TYPES = ["saas", "agency", "ecommerce", "restaurant", "education", "event", "fitness", "nonprofit", "portfolio"]
TONES = ["bold", "minimal", "playful", "luxury", "futuristic", "earthy"]
BUSINESS_GOALS = [
    "increase enterprise demo bookings",
    "improve trial-to-paid conversion",
    "raise average order value",
    "boost reservations and repeat visits",
    "expand membership signups",
    "increase donations and sponsor retention",
]
FEATURE_CLUSTERS = [
    ["pricing", "faq", "testimonials"],
    ["case studies", "lead capture", "metrics"],
    ["booking flow", "menu", "location map"],
    ["curriculum", "outcomes", "social proof"],
    ["catalog", "benefits", "reviews"],
    ["agenda", "tickets", "speaker spotlights"],
]
AUDIENCE_CLUSTERS = [
    "growth-stage founders chasing revenue efficiency",
    "operations teams replacing manual workflows",
    "local customers ready to buy today",
    "enterprise buyers who need confidence before they convert",
    "members who respond to clarity, trust, and fast action",
]


@dataclass(frozen=True)
class CurriculumConfig:
    mode: GenerationMode
    train_samples: int = 96
    val_samples: int = 16
    max_sections: int = 7
    seed: int = 42


def load_curriculum_config(config_path: Path) -> CurriculumConfig:
    payload = json.loads(config_path.read_text(encoding="utf-8"))
    return CurriculumConfig(
        mode=GenerationMode(payload["mode"]),
        train_samples=int(payload.get("train_samples", 96)),
        val_samples=int(payload.get("val_samples", 16)),
        max_sections=int(payload.get("max_sections", 7)),
        seed=int(payload.get("seed", 42)),
    )


def _prompt_embedding(prompt: str) -> list[float]:
    values = [((ord(char) % 31) / 31.0) for char in prompt[:32]]
    if not values:
        values = [0.1]
    if len(values) < 32:
        values.extend([sum(values) / len(values)] * (32 - len(values)))
    return values[:32]


def _make_prompt(rng: random.Random, mode: GenerationMode, max_sections: int) -> str:
    site_type = rng.choice(SITE_TYPES)
    tone = rng.choice(TONES)
    audience = rng.choice(AUDIENCE_CLUSTERS)
    business_goal = rng.choice(BUSINESS_GOALS)
    features = rng.choice(FEATURE_CLUSTERS)
    mode_phrase = {
        GenerationMode.AGENTIC: "Use coordinated sub-agents for layout, style, logic, and validation.",
        GenerationMode.REGULAR: "Reason through edge cases and repair mistakes before finalizing.",
        GenerationMode.EFFICIENCY: "Keep the site lean, fast, and conversion-focused.",
    }[mode]
    feature_phrase = ", ".join(features)
    return (
        f"Build a {tone} {site_type} website for {audience}. "
        f"The business goal is to {business_goal}. "
        f"Include {feature_phrase}. "
        f"Limit the experience to {max_sections} major sections. "
        f"{mode_phrase}"
    )


def _make_target(mode: GenerationMode, prompt: str) -> str:
    profile = get_mode_profile(mode)
    if mode == GenerationMode.AGENTIC:
        return (
            "Agentic objective: split the request into layout, logic, style, and validation workstreams. "
            f"Focus areas: {', '.join(profile.training_focus)}. "
            f"User brief: {prompt}"
        )
    if mode == GenerationMode.REGULAR:
        return (
            "Regular objective: analyze edge cases, semantic structure, responsive behavior, and self-critique before output. "
            f"Focus areas: {', '.join(profile.training_focus)}. "
            f"User brief: {prompt}"
        )
    return (
        "Efficiency objective: compress reasoning to the critical path while preserving CTA clarity and responsive layout safety. "
        f"Focus areas: {', '.join(profile.training_focus)}. "
        f"User brief: {prompt}"
    )


def build_curriculum_examples(config: CurriculumConfig) -> list[dict]:
    rng = random.Random(config.seed)
    total = config.train_samples + config.val_samples
    rows: list[dict] = []
    for _ in range(total):
        prompt = _make_prompt(rng, config.mode, config.max_sections)
        prompt_embedding = _prompt_embedding(prompt)
        spec = build_site_spec(prompt, prompt_embedding, config.max_sections)
        if config.mode == GenerationMode.AGENTIC:
            spec.reasoning_trace.extend(
                [
                    "Agent: layout assigned the section narrative.",
                    "Agent: logic validated conversion flow and CTA path.",
                    "Agent: style tuned tone and theme consistency.",
                    "Agent: validation approved the merged output.",
                ]
            )
        elif config.mode == GenerationMode.REGULAR:
            spec.reasoning_trace.extend(
                [
                    "Edge-case review: verify mobile-safe section order and CTA persistence.",
                    "Self-critique: tighten semantic HTML, proof placement, and responsive CSS coverage.",
                ]
            )
        else:
            spec.reasoning_trace.extend(
                [
                    "Efficiency pass: preserve hero, offer, proof, and contact path with minimal overhead.",
                    "Critical repair: ensure CSS responsiveness and valid script hooks.",
                ]
            )
        files = render_site(spec)
        rows.append(
            {
                "mode": config.mode.value,
                "prompt": prompt,
                "target": _make_target(config.mode, prompt),
                "site_type": spec.site_type,
                "tone": spec.tone,
                "html": files["index.html"],
                "css": files["styles.css"],
                "js": files["script.js"],
                "spec": spec.model_dump(),
            }
        )
    return rows


def write_curriculum(config: CurriculumConfig, output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = build_curriculum_examples(config)
    train_rows = rows[: config.train_samples]
    val_rows = rows[config.train_samples :]
    train_path = output_dir / f"{config.mode.value}-train.jsonl"
    val_path = output_dir / f"{config.mode.value}-val.jsonl"
    train_path.write_text("\n".join(json.dumps(row) for row in train_rows) + "\n", encoding="utf-8")
    val_path.write_text("\n".join(json.dumps(row) for row in val_rows) + "\n", encoding="utf-8")
    return train_path, val_path
