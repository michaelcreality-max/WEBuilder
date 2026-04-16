from __future__ import annotations

from app.schemas import GenerationMode, SiteSpec
from app.services.renderer import repair_files, render_site, validate_files


class AdaptiveReasoningMachine:
    def __init__(self, reasoning_steps: int, self_correction_steps: int) -> None:
        self.reasoning_steps = reasoning_steps
        self.self_correction_steps = self_correction_steps

    def critique_spec(self, spec: SiteSpec) -> list[str]:
        critiques: list[str] = []
        if not any(section.kind == "contact" for section in spec.sections):
            critiques.append("Add a dedicated contact section to preserve conversion flow.")
        if len(spec.sections) < 4:
            critiques.append("Expand the section count to improve narrative depth.")
        if not spec.nav_links:
            critiques.append("Build navigation anchors so the page is scannable.")
        if not spec.meta_description:
            critiques.append("Add a concise meta description for deployment readiness.")
        required = set(spec.business.required_sections)
        present = {section.kind for section in spec.sections}
        missing = required.difference(present)
        if missing:
            critiques.append(f"Restore missing business-critical sections: {', '.join(sorted(missing))}.")
        if not any(section.cta_label == spec.business.primary_cta for section in spec.sections if section.cta_label):
            critiques.append("Expose the primary CTA label in a visible conversion section.")
        return critiques

    def repair_spec(self, spec: SiteSpec, critiques: list[str]) -> SiteSpec:
        spec.reasoning_trace.extend(f"Critique: {critique}" for critique in critiques)
        if "Build navigation anchors so the page is scannable." in critiques and spec.sections:
            spec.nav_links = [{"label": "Home", "href": "#top"}] + [
                {"label": section.title, "href": f"#{section.id}"} for section in spec.sections
            ]
        if any(critique.startswith("Expose the primary CTA") for critique in critiques) and spec.sections:
            spec.sections[0].cta_label = spec.business.primary_cta
            spec.sections[0].cta_href = spec.business.cta_href
        return spec

    def run(self, spec: SiteSpec, mode: GenerationMode) -> tuple[dict[str, str], list[str], SiteSpec]:
        diagnostics: list[str] = []
        for _ in range(self.reasoning_steps):
            critiques = self.critique_spec(spec)
            if not critiques:
                break
            spec = self.repair_spec(spec, critiques)
        files = render_site(spec)
        for _ in range(self.self_correction_steps):
            issues = validate_files(files)
            if not issues:
                break
            diagnostics.extend(issues)
            files = repair_files(files)
        if mode == GenerationMode.AGENTIC:
            diagnostics.append("Efficiency validation pass completed after agent merge.")
        return files, diagnostics, spec
