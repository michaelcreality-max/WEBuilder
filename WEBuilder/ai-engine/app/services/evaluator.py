from __future__ import annotations

from statistics import mean
from typing import Any

from app.schemas import GenerationMode, SiteSpec
from app.services.renderer import validate_files


def _present(value: bool) -> float:
    return 1.0 if value else 0.0


def evaluate_site_output(files: dict[str, str], spec: SiteSpec, mode: GenerationMode) -> dict[str, Any]:
    html = files.get("index.html", "")
    css = files.get("styles.css", "")
    javascript = files.get("script.js", "")
    validation_issues = validate_files(files)

    section_kinds = {section.kind for section in spec.sections}
    required_sections = set(spec.business.required_sections)
    required_present = required_sections.intersection(section_kinds)
    trust_sections = {"testimonials", "metrics", "case-studies", "stories", "impact"}

    checks = {
        "html_valid": _present(not any("HTML" in issue for issue in validation_issues)),
        "css_valid": _present(not any("CSS" in issue for issue in validation_issues)),
        "js_valid": _present(not any("JavaScript" in issue for issue in validation_issues)),
        "responsive_css": _present("@media" in css),
        "meta_description": _present(bool(spec.meta_description) and '<meta name="description"' in html),
        "navigation": _present(bool(spec.nav_links) and "<nav>" in html),
        "primary_cta": _present(
            spec.business.primary_cta.lower() in html.lower()
            or any(section.cta_label.lower() == spec.business.primary_cta.lower() for section in spec.sections if section.cta_label)
        ),
        "contact_path": _present("contact" in section_kinds or "#contact" in html.lower()),
        "trust_signal": _present(bool(section_kinds.intersection(trust_sections)) or bool(spec.business.trust_signals)),
        "required_sections": len(required_present) / max(1, len(required_sections)) if required_sections else 1.0,
        "interactive_layer": _present("addEventListener" in javascript and "IntersectionObserver" in javascript),
        "revenue_alignment": _present(any(driver.lower() in html.lower() for driver in spec.business.revenue_drivers)),
    }

    if mode == GenerationMode.AGENTIC:
        checks["mode_compliance"] = _present(
            any("Agent" in trace or "ensemble" in trace.lower() for trace in spec.reasoning_trace)
            and any("validation" in trace.lower() or "critique" in trace.lower() for trace in spec.reasoning_trace)
        )
    elif mode == GenerationMode.REGULAR:
        checks["mode_compliance"] = _present(
            len(spec.reasoning_trace) >= 2
            and any("critique" in trace.lower() or "edge" in trace.lower() for trace in spec.reasoning_trace)
        )
    else:
        checks["mode_compliance"] = _present(
            len(spec.sections) <= 6
            and len(spec.reasoning_trace) <= 4
            and not any("incomplete" in issue.lower() for issue in validation_issues)
        )

    website_quality = mean(
        [
            checks["html_valid"],
            checks["css_valid"],
            checks["js_valid"],
            checks["responsive_css"],
            checks["navigation"],
            checks["interactive_layer"],
        ]
    )
    conversion_score = mean(
        [
            checks["primary_cta"],
            checks["contact_path"],
            checks["trust_signal"],
            checks["required_sections"],
            checks["revenue_alignment"],
        ]
    )
    compliance_score = mean([checks["meta_description"], checks["mode_compliance"], checks["required_sections"]])

    issues: list[str] = []
    if checks["required_sections"] < 1.0:
        missing = ", ".join(sorted(required_sections.difference(section_kinds)))
        issues.append(f"Missing business-critical sections: {missing}")
    if not checks["primary_cta"]:
        issues.append("Primary CTA is not clearly exposed in the rendered HTML.")
    if not checks["trust_signal"]:
        issues.append("Trust-building proof sections are thin for a conversion-focused launch.")
    if not checks["responsive_css"]:
        issues.append("Responsive CSS media queries were not detected.")
    issues.extend(validation_issues)

    return {
        "checks": checks,
        "website_quality": round(website_quality, 4),
        "conversion_score": round(conversion_score, 4),
        "compliance_score": round(compliance_score, 4),
        "issues": issues,
    }
