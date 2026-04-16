from __future__ import annotations

import asyncio

import torch

from app.schemas import SiteSpec
from app.services.specs import PALETTES, build_site_spec


class BaseAgent:
    name = "base"

    async def run(self, prompt: str, prompt_embedding: torch.Tensor, max_sections: int) -> dict:
        raise NotImplementedError


class LayoutAgent(BaseAgent):
    name = "layout"

    async def run(self, prompt: str, prompt_embedding: torch.Tensor, max_sections: int) -> dict:
        spec = build_site_spec(prompt, prompt_embedding, max_sections)
        return {"sections": spec.sections, "nav_links": spec.nav_links, "site_type": spec.site_type}


class LogicAgent(BaseAgent):
    name = "logic"

    async def run(self, prompt: str, prompt_embedding: torch.Tensor, max_sections: int) -> dict:
        lower = prompt.lower()
        return {
            "interactions": {
                "enable_reveal": True,
                "enable_smooth_scroll": True,
                "enable_theme_glow": "minimal" not in lower,
                "enable_faq_toggle": True,
                "enable_form_notice": "contact" in lower or "lead" in lower,
            }
        }


class StyleAgent(BaseAgent):
    name = "style"

    async def run(self, prompt: str, prompt_embedding: torch.Tensor, max_sections: int) -> dict:
        lower = prompt.lower()
        magnitude = prompt_embedding.abs().mean().item()
        tone = "futuristic"
        if "minimal" in lower or "clean" in lower:
            tone = "minimal"
        elif "playful" in lower or "friendly" in lower:
            tone = "playful"
        elif "earthy" in lower or "natural" in lower:
            tone = "earthy"
        elif magnitude < 0.05:
            tone = "bold"
        if "luxury" in lower:
            tone = "luxury"
        return {"theme": PALETTES[tone], "tone": tone}


class ValidationAgent(BaseAgent):
    name = "validation"

    async def run(self, prompt: str, prompt_embedding: torch.Tensor, max_sections: int) -> dict:
        needs_contact = "contact" in prompt.lower() or "lead" in prompt.lower()
        return {
            "must_include_contact": needs_contact,
            "critique": "Ensure the final site has a clear call to action and mobile-safe spacing.",
        }


async def run_agent_group(prompt: str, prompt_embedding: torch.Tensor, max_sections: int) -> dict:
    agents = [LayoutAgent(), LogicAgent(), StyleAgent(), ValidationAgent()]
    results = await asyncio.gather(*(agent.run(prompt, prompt_embedding, max_sections) for agent in agents))
    merged: dict = {}
    for result in results:
        merged.update(result)
    return merged
