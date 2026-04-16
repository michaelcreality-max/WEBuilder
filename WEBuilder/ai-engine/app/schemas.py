from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class GenerationMode(str, Enum):
    AGENTIC = "agentic"
    REGULAR = "regular"
    EFFICIENCY = "efficiency"


class ThemeSpec(BaseModel):
    accent: str
    accent_alt: str
    background: str
    surface: str
    text: str
    muted: str
    font_family: str
    radius: str = "20px"
    shadow: str = "0 20px 60px rgba(0, 0, 0, 0.16)"


class SectionSpec(BaseModel):
    id: str
    kind: str
    title: str
    eyebrow: str = ""
    body: str
    cta_label: str = ""
    cta_href: str = ""
    items: list[str] = Field(default_factory=list)
    metrics: list[dict[str, str]] = Field(default_factory=list)


class InteractionSpec(BaseModel):
    enable_reveal: bool = True
    enable_smooth_scroll: bool = True
    enable_theme_glow: bool = True
    enable_faq_toggle: bool = True
    enable_form_notice: bool = True


class BusinessSpec(BaseModel):
    audience: str
    conversion_goal: str
    monetization_model: str
    primary_cta: str
    cta_href: str = "#contact"
    revenue_drivers: list[str] = Field(default_factory=list)
    trust_signals: list[str] = Field(default_factory=list)
    differentiators: list[str] = Field(default_factory=list)
    required_sections: list[str] = Field(default_factory=list)


class SiteSpec(BaseModel):
    title: str
    meta_description: str
    site_type: str
    tone: str
    theme: ThemeSpec
    business: BusinessSpec
    sections: list[SectionSpec]
    interactions: InteractionSpec = Field(default_factory=InteractionSpec)
    nav_links: list[dict[str, str]] = Field(default_factory=list)
    footer_text: str
    reasoning_trace: list[str] = Field(default_factory=list)


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=8, max_length=5000)
    mode: GenerationMode = GenerationMode.REGULAR
    max_sections: int = Field(default=6, ge=3, le=10)
    project_context: dict[str, Any] = Field(default_factory=dict)


class FileArtifact(BaseModel):
    filename: str
    content: str


class GenerationResponse(BaseModel):
    mode: GenerationMode
    files: dict[str, str]
    spec: SiteSpec
    diagnostics: list[str] = Field(default_factory=list)
    evaluation: dict[str, Any] = Field(default_factory=dict)


class StreamEvent(BaseModel):
    type: str
    file: str | None = None
    chunk: str | None = None
    message: str | None = None
    files: dict[str, str] | None = None
    diagnostics: list[str] | None = None
    spec: dict[str, Any] | None = None
    evaluation: dict[str, Any] | None = None


class TrainingMetric(BaseModel):
    step: int
    split: str
    loss: float
    accuracy: float
    learning_rate: float
    gpu_memory_mb: float = 0.0
    gpu_utilization: float = 0.0
    website_quality: float = 0.0
    conversion_score: float = 0.0
    compliance_score: float = 0.0
