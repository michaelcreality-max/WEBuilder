from __future__ import annotations

import asyncio
import random

import numpy as np
import torch

from app.config import get_settings
from app.models.agents import run_agent_group
from app.models.arm import AdaptiveReasoningMachine
from app.models.backbones import HybridMambaTransformer, OptimizedTransformerCore, build_efficiency_core
from app.schemas import GenerateRequest, GenerationMode, GenerationResponse, SiteSpec, StreamEvent
from app.services.evaluator import evaluate_site_output
from app.services.specs import PALETTES, build_site_spec
from app.tokenizer import HashedTokenizer
from app.utils import chunk_text, read_latest_metrics
from app.training.profiles import get_mode_profile


class LocalGenerationEngine:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.device = self._select_device(self.settings.device)
        self.tokenizer = HashedTokenizer(vocab_size=4096)
        torch.manual_seed(self.settings.random_seed)
        np.random.seed(self.settings.random_seed)
        random.seed(self.settings.random_seed)
        self.agentic_model = HybridMambaTransformer(vocab_size=self.tokenizer.vocab_size).to(self.device)
        self.regular_model = OptimizedTransformerCore(vocab_size=self.tokenizer.vocab_size).to(self.device)
        self.efficiency_model = build_efficiency_core(self.regular_model).to(self.device)

    @staticmethod
    def _select_device(device_name: str) -> torch.device:
        if device_name == "auto":
            return torch.device("cuda" if torch.cuda.is_available() else "cpu")
        return torch.device(device_name)

    def _model_for_mode(self, mode: GenerationMode):
        if mode == GenerationMode.AGENTIC:
            return self.agentic_model
        if mode == GenerationMode.EFFICIENCY:
            return self.efficiency_model
        return self.regular_model

    def _encode_prompt(self, prompt: str, mode: GenerationMode) -> torch.Tensor:
        model = self._model_for_mode(mode)
        tokens = self.tokenizer.encode(prompt, max_length=192).unsqueeze(0).to(self.device)
        with torch.no_grad():
            embedding = model.encode(tokens).squeeze(0).cpu()
        return embedding

    async def _build_agentic_spec(self, request: GenerateRequest, prompt_embedding: torch.Tensor) -> SiteSpec:
        merged = await run_agent_group(request.prompt, prompt_embedding, request.max_sections)
        spec = build_site_spec(request.prompt, prompt_embedding, request.max_sections)
        if merged.get("sections"):
            spec.sections = merged["sections"]
        if merged.get("nav_links"):
            spec.nav_links = merged["nav_links"]
        if merged.get("theme"):
            spec.theme = merged["theme"]
        if merged.get("tone"):
            spec.tone = merged["tone"]
        interactions = merged.get("interactions")
        if interactions:
            spec.interactions = spec.interactions.model_copy(update=interactions)
        if merged.get("must_include_contact") and not any(section.kind == "contact" for section in spec.sections):
            spec.sections.append(build_site_spec("contact form follow up", prompt_embedding, 4).sections[-1])
        spec.reasoning_trace.extend(
            [
                "Agent: layout designed the section hierarchy.",
                "Agent: logic protected the conversion path.",
                "Agent: style aligned theme and positioning.",
                "Agent: validation checked the merged output.",
                merged.get("critique", "Agent ensemble completed."),
            ]
        )
        return spec

    async def generate(self, request: GenerateRequest) -> GenerationResponse:
        profile = get_mode_profile(request.mode)
        prompt_embedding = self._encode_prompt(request.prompt, request.mode)
        if request.mode == GenerationMode.AGENTIC:
            spec = await self._build_agentic_spec(request, prompt_embedding)
            reasoning_steps = profile.reasoning_steps
        else:
            spec = build_site_spec(request.prompt, prompt_embedding, request.max_sections)
            if request.mode == GenerationMode.EFFICIENCY:
                spec.theme = PALETTES["minimal"] if "minimal" in request.prompt.lower() else spec.theme
                spec.reasoning_trace.append("Efficiency profile: compress to the essential conversion path.")
            else:
                spec.reasoning_trace.append("Regular profile: review edge cases before finalizing.")
            reasoning_steps = profile.reasoning_steps

        arm = AdaptiveReasoningMachine(
            reasoning_steps=reasoning_steps,
            self_correction_steps=profile.self_correction_steps,
        )
        files, diagnostics, repaired_spec = arm.run(spec, request.mode)
        evaluation = evaluate_site_output(files, repaired_spec, request.mode)
        diagnostics.extend(evaluation["issues"])
        deduped_diagnostics = list(dict.fromkeys(diagnostics))
        return GenerationResponse(
            mode=request.mode,
            files=files,
            spec=repaired_spec,
            diagnostics=deduped_diagnostics,
            evaluation=evaluation,
        )

    async def stream_generate(self, request: GenerateRequest):
        response = await self.generate(request)
        yield StreamEvent(type="status", message="Planning site structure").model_dump_json()
        for filename, content in response.files.items():
            yield StreamEvent(type="status", message=f"Rendering {filename}").model_dump_json()
            for chunk in chunk_text(content, self.settings.stream_chunk_size):
                yield StreamEvent(type="delta", file=filename, chunk=chunk).model_dump_json()
                await asyncio.sleep(0)
        yield StreamEvent(
            type="complete",
            files=response.files,
            diagnostics=response.diagnostics,
            spec=response.spec.model_dump(),
            evaluation=response.evaluation,
            message="Generation complete",
        ).model_dump_json()

    def latest_training_metrics(self) -> list[dict]:
        return read_latest_metrics(self.settings.runs_dir)

    async def evaluate_request(self, request: GenerateRequest) -> dict:
        response = await self.generate(request)
        return response.evaluation
