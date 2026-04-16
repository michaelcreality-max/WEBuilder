from __future__ import annotations

import math
import re
from dataclasses import dataclass

from app.schemas import BusinessSpec, InteractionSpec, SectionSpec, SiteSpec, ThemeSpec
from app.utils import slugify


SITE_TYPE_RULES = {
    "portfolio": ["portfolio", "designer", "photographer", "creative", "freelance"],
    "restaurant": ["restaurant", "cafe", "menu", "dining", "bar"],
    "saas": ["saas", "software", "startup", "platform", "app", "dashboard"],
    "agency": ["agency", "studio", "consulting", "marketing", "brand"],
    "ecommerce": ["shop", "store", "ecommerce", "product", "catalog"],
    "event": ["event", "conference", "summit", "festival", "meetup"],
    "education": ["school", "course", "academy", "learning", "bootcamp"],
    "fitness": ["fitness", "gym", "wellness", "coach", "training"],
    "nonprofit": ["nonprofit", "charity", "donate", "community", "impact"],
}

TONE_RULES = {
    "bold": ["bold", "edgy", "dramatic", "confident"],
    "minimal": ["minimal", "clean", "simple", "quiet"],
    "playful": ["playful", "fun", "bright", "friendly"],
    "luxury": ["luxury", "premium", "elegant", "refined"],
    "futuristic": ["futuristic", "tech", "modern", "innovative"],
    "earthy": ["organic", "earthy", "natural", "sustainable"],
}

PALETTES = {
    "bold": ThemeSpec(accent="#F25C54", accent_alt="#F7B267", background="#10121A", surface="#181B27", text="#F9FAFB", muted="#A6ADBB", font_family="Space Grotesk, Avenir Next, Segoe UI, sans-serif"),
    "minimal": ThemeSpec(accent="#1D4ED8", accent_alt="#60A5FA", background="#F5F7FB", surface="#FFFFFF", text="#0F172A", muted="#64748B", font_family="Manrope, Avenir Next, Segoe UI, sans-serif", shadow="0 20px 50px rgba(15, 23, 42, 0.10)"),
    "playful": ThemeSpec(accent="#FF7A59", accent_alt="#FDB022", background="#FFF8F0", surface="#FFFFFF", text="#2D1B10", muted="#8A6C5C", font_family="Cabinet Grotesk, Avenir Next, Segoe UI, sans-serif", shadow="0 20px 50px rgba(255, 122, 89, 0.14)"),
    "luxury": ThemeSpec(accent="#C6A664", accent_alt="#F0D9A7", background="#171412", surface="#201C19", text="#F7F3EA", muted="#BFB4A4", font_family="Canela, Georgia, serif"),
    "futuristic": ThemeSpec(accent="#14B8A6", accent_alt="#22D3EE", background="#07131A", surface="#10232C", text="#E6FFFB", muted="#7FB8C5", font_family="Sora, Avenir Next, Segoe UI, sans-serif"),
    "earthy": ThemeSpec(accent="#5B8C5A", accent_alt="#A7C957", background="#F6F3EE", surface="#FFFDF8", text="#283618", muted="#6B705C", font_family="DM Sans, Avenir Next, Segoe UI, sans-serif", shadow="0 20px 50px rgba(91, 140, 90, 0.10)"),
}

SITE_STRATEGIES = {
    "portfolio": {
        "audience": "clients comparing creative talent and delivery quality",
        "conversion_goal": "win qualified inbound project leads",
        "monetization_model": "service retainers and premium project packages",
        "primary_cta": "Start a Project",
        "revenue_drivers": ["portfolio trust", "premium positioning", "inbound consultations"],
        "trust_signals": ["selected work", "client results", "process clarity"],
        "differentiators": ["distinct visual authorship", "tight delivery cadence", "clear project structure"],
        "required_sections": ["hero", "work", "process", "testimonials", "contact"],
    },
    "restaurant": {
        "audience": "diners deciding where to book next",
        "conversion_goal": "convert browsers into reservations and private dining inquiries",
        "monetization_model": "reservations, events, and premium dining experiences",
        "primary_cta": "Book a Table",
        "revenue_drivers": ["reservations", "private dining", "repeat visits"],
        "trust_signals": ["chef highlights", "guest reviews", "location confidence"],
        "differentiators": ["signature menu", "atmosphere", "easy booking path"],
        "required_sections": ["hero", "menu", "highlights", "testimonials", "contact"],
    },
    "saas": {
        "audience": "buyers who need confidence before they schedule or start a trial",
        "conversion_goal": "increase demos, trials, and paid conversions",
        "monetization_model": "subscription tiers with expansion revenue",
        "primary_cta": "Book Demo",
        "revenue_drivers": ["demo bookings", "trial activation", "plan upgrades"],
        "trust_signals": ["customer logos", "security confidence", "measurable outcomes"],
        "differentiators": ["workflow speed", "automation depth", "fast deployment"],
        "required_sections": ["hero", "features", "workflow", "pricing", "faq", "contact"],
    },
    "agency": {
        "audience": "operators seeking a team that can ship and grow revenue",
        "conversion_goal": "turn visitors into strategy calls and retained engagements",
        "monetization_model": "service retainers and transformation projects",
        "primary_cta": "Schedule Strategy Call",
        "revenue_drivers": ["consultations", "retainers", "upsell programs"],
        "trust_signals": ["case studies", "revenue metrics", "delivery approach"],
        "differentiators": ["cross-functional execution", "speed to launch", "commercial thinking"],
        "required_sections": ["hero", "services", "case-studies", "metrics", "contact"],
    },
    "ecommerce": {
        "audience": "shoppers who need confidence and urgency to purchase",
        "conversion_goal": "increase average order value and repeat purchases",
        "monetization_model": "direct product sales and bundled offers",
        "primary_cta": "Shop Collection",
        "revenue_drivers": ["conversion rate", "average order value", "repeat orders"],
        "trust_signals": ["reviews", "shipping clarity", "product proof"],
        "differentiators": ["curated catalog", "clear value stack", "fast checkout path"],
        "required_sections": ["hero", "products", "benefits", "testimonials", "contact"],
    },
    "event": {
        "audience": "attendees deciding whether to register now",
        "conversion_goal": "increase registrations, sponsorship, and waitlist capture",
        "monetization_model": "ticket sales and sponsor packages",
        "primary_cta": "Get Tickets",
        "revenue_drivers": ["ticket sales", "sponsorships", "upsell workshops"],
        "trust_signals": ["speaker lineup", "agenda clarity", "attendee proof"],
        "differentiators": ["caliber of speakers", "tight agenda", "clear event value"],
        "required_sections": ["hero", "agenda", "speakers", "tickets", "faq", "contact"],
    },
    "education": {
        "audience": "learners looking for credible outcomes and a clear path to enroll",
        "conversion_goal": "increase applications, enrollments, and cohort completion",
        "monetization_model": "tuition, cohort fees, and premium mentorship",
        "primary_cta": "Apply Now",
        "revenue_drivers": ["enrollments", "premium mentorship", "cohort upgrades"],
        "trust_signals": ["curriculum depth", "outcomes", "student stories"],
        "differentiators": ["clear pathway", "practical outcomes", "mentor access"],
        "required_sections": ["hero", "curriculum", "benefits", "testimonials", "contact"],
    },
    "fitness": {
        "audience": "prospects comparing programs, outcomes, and coaching trust",
        "conversion_goal": "increase memberships, class bookings, and consultations",
        "monetization_model": "memberships, sessions, and premium plans",
        "primary_cta": "Start Training",
        "revenue_drivers": ["membership signups", "class bookings", "coaching upsells"],
        "trust_signals": ["coach credibility", "member results", "program clarity"],
        "differentiators": ["outcome-driven programs", "high accountability", "structured progression"],
        "required_sections": ["hero", "programs", "results", "testimonials", "contact"],
    },
    "nonprofit": {
        "audience": "supporters ready to contribute, donate, or volunteer",
        "conversion_goal": "increase donations and community participation",
        "monetization_model": "donations, sponsorships, and recurring memberships",
        "primary_cta": "Donate Today",
        "revenue_drivers": ["donations", "recurring giving", "sponsor partnerships"],
        "trust_signals": ["impact numbers", "stories", "mission clarity"],
        "differentiators": ["measurable impact", "transparent operations", "community proof"],
        "required_sections": ["hero", "mission", "impact", "stories", "contact"],
    },
}


@dataclass
class PromptBrief:
    site_type: str
    tone: str
    title: str
    headline: str
    meta_description: str
    audience: str
    conversion_goal: str
    monetization_model: str
    primary_cta: str
    revenue_drivers: list[str]
    trust_signals: list[str]
    differentiators: list[str]
    required_sections: list[str]
    keywords: list[str]


def summarize_prompt(prompt: str) -> str:
    cleaned = re.sub(r"\s+", " ", prompt).strip()
    sentence = cleaned.split(".")[0]
    return sentence[:180]


def infer_site_type(prompt: str) -> str:
    lower = prompt.lower()
    best_type = "saas"
    best_score = -1
    for site_type, keywords in SITE_TYPE_RULES.items():
        score = sum(1 for keyword in keywords if keyword in lower)
        if score > best_score:
            best_type = site_type
            best_score = score
    return best_type


def infer_tone(prompt: str) -> str:
    lower = prompt.lower()
    best_tone = "futuristic"
    best_score = -1
    for tone, keywords in TONE_RULES.items():
        score = sum(1 for keyword in keywords if keyword in lower)
        if score > best_score:
            best_tone = tone
            best_score = score
    return best_tone


def infer_title(prompt: str, site_type: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9\s]", " ", prompt)
    words = [word.capitalize() for word in cleaned.split() if len(word) > 2][:5]
    if words:
        return " ".join(words)
    return f"{site_type.capitalize()} Studio"


def extract_keywords(prompt: str) -> list[str]:
    words = re.findall(r"[A-Za-z][A-Za-z-]{2,}", prompt.lower())
    seen: list[str] = []
    for word in words:
        if word not in seen:
            seen.append(word)
    return seen[:16]


def infer_primary_cta(prompt: str, site_type: str) -> str:
    lower = prompt.lower()
    if "trial" in lower:
        return "Start Free Trial"
    if "demo" in lower:
        return "Book Demo"
    if "book" in lower and site_type == "restaurant":
        return "Book a Table"
    if "donate" in lower:
        return "Donate Today"
    if "apply" in lower:
        return "Apply Now"
    if "shop" in lower or "buy" in lower:
        return "Shop Collection"
    return SITE_STRATEGIES[site_type]["primary_cta"]


def derive_required_sections(prompt: str, site_type: str) -> list[str]:
    lower = prompt.lower()
    required = list(SITE_STRATEGIES[site_type]["required_sections"])
    prompt_to_sections = {
        "pricing": "pricing",
        "faq": "faq",
        "testimonial": "testimonials",
        "case study": "case-studies",
        "speaker": "speakers",
        "ticket": "tickets",
        "menu": "menu",
        "product": "products",
    }
    for keyword, section in prompt_to_sections.items():
        if keyword in lower and section not in required:
            required.insert(-1, section)
    seen: list[str] = []
    for section in required:
        if section not in seen:
            seen.append(section)
    return seen


def build_brief(prompt: str) -> PromptBrief:
    site_type = infer_site_type(prompt)
    tone = infer_tone(prompt)
    strategy = SITE_STRATEGIES[site_type]
    title = infer_title(prompt, site_type)
    summary = summarize_prompt(prompt)
    headline = summary[:72].rstrip() if len(summary.split()) > 4 else title
    keywords = extract_keywords(prompt)
    return PromptBrief(
        site_type=site_type,
        tone=tone,
        title=title,
        headline=headline,
        meta_description=summary[:150],
        audience=strategy["audience"],
        conversion_goal=strategy["conversion_goal"],
        monetization_model=strategy["monetization_model"],
        primary_cta=infer_primary_cta(prompt, site_type),
        revenue_drivers=list(strategy["revenue_drivers"]),
        trust_signals=list(strategy["trust_signals"]),
        differentiators=list(strategy["differentiators"]),
        required_sections=derive_required_sections(prompt, site_type),
        keywords=keywords,
    )


def rank_layouts(prompt_embedding: object | None, candidate_names: list[str]) -> list[str]:
    if prompt_embedding is None:
        return list(candidate_names)
    try:
        if hasattr(prompt_embedding, "numel"):
            if not prompt_embedding.numel():
                return list(candidate_names)
            magnitude = prompt_embedding.abs().mean().item()
        else:
            values = [abs(float(value)) for value in prompt_embedding]
            if not values:
                return list(candidate_names)
            magnitude = sum(values) / len(values)
    except Exception:
        return list(candidate_names)
    scores: list[tuple[str, float]] = []
    for index, candidate in enumerate(candidate_names):
        score = math.cos((index + 1) * magnitude) + (0.2 if candidate in {"contact", "pricing"} else 0.0)
        scores.append((candidate, score))
    ranked = sorted(scores, key=lambda item: item[1], reverse=True)
    return [name for name, _ in ranked]


def build_nav_links(section_order: list[str]) -> list[dict[str, str]]:
    nav = [{"label": "Home", "href": "#top"}]
    for section in section_order:
        nav.append({"label": section.replace("-", " ").title(), "href": f"#{slugify(section)}"})
    return nav


def make_items(prefix: str, keywords: list[str], emphasis: list[str], count: int = 3) -> list[str]:
    source = keywords or ["strategy", "design", "delivery"]
    items: list[str] = []
    for index in range(count):
        word = source[index % len(source)]
        focus = emphasis[index % len(emphasis)]
        items.append(f"{prefix} {word.replace('-', ' ')} through {focus} and commercial clarity.")
    return items


def build_business_spec(brief: PromptBrief) -> BusinessSpec:
    return BusinessSpec(
        audience=brief.audience,
        conversion_goal=brief.conversion_goal,
        monetization_model=brief.monetization_model,
        primary_cta=brief.primary_cta,
        cta_href="#contact",
        revenue_drivers=brief.revenue_drivers,
        trust_signals=brief.trust_signals,
        differentiators=brief.differentiators,
        required_sections=brief.required_sections,
    )


def section_from_kind(kind: str, brief: PromptBrief, business: BusinessSpec) -> SectionSpec:
    if kind == "hero":
        return SectionSpec(
            id="hero",
            kind="hero",
            eyebrow=brief.site_type.upper(),
            title=brief.headline,
            body=f"A focused experience for {business.audience}, designed to {business.conversion_goal}.",
            cta_label=business.primary_cta,
            cta_href=business.cta_href,
            metrics=[
                {"label": "Model", "value": business.monetization_model.split()[0].title()},
                {"label": "Primary Goal", "value": "Conversion"},
                {"label": "Audience", "value": "Qualified Buyers"},
            ],
        )
    if kind in {"features", "services", "benefits", "workflow", "process", "curriculum", "programs", "mission"}:
        return SectionSpec(
            id=slugify(kind),
            kind=kind,
            eyebrow="CORE SYSTEM",
            title=kind.replace("-", " ").title(),
            body="Designed to reduce friction, clarify value, and move the user toward a strong next step.",
            items=make_items("Built to improve", brief.keywords, business.differentiators, 3),
        )
    if kind in {"work", "case-studies", "products", "agenda", "menu", "highlights", "speakers", "tickets", "impact", "stories", "results"}:
        return SectionSpec(
            id=slugify(kind),
            kind=kind,
            eyebrow="PROOF",
            title=kind.replace("-", " ").title(),
            body=f"Highlights that support {business.conversion_goal}.",
            items=make_items("Show", brief.keywords, business.trust_signals, 4),
        )
    if kind == "pricing":
        return SectionSpec(
            id="pricing",
            kind="pricing",
            eyebrow="REVENUE MODEL",
            title="Pricing That Moves Decisions Forward",
            body=f"Structured around {business.monetization_model}.",
            items=[f"Revenue driver: {driver}" for driver in business.revenue_drivers],
            cta_label=business.primary_cta,
            cta_href=business.cta_href,
        )
    if kind in {"testimonials", "faq"}:
        prefix = "Answer" if kind == "faq" else "Proof point"
        return SectionSpec(
            id=slugify(kind),
            kind=kind,
            eyebrow="TRUST",
            title=kind.replace("-", " ").title(),
            body="Signals that reduce hesitation and make the next click easier.",
            items=make_items(prefix, brief.keywords, business.trust_signals, 3),
        )
    if kind == "metrics":
        return SectionSpec(
            id="metrics",
            kind="metrics",
            eyebrow="IMPACT",
            title="Commercial Signals",
            body="The information hierarchy is tuned to performance, confidence, and clear action.",
            metrics=[
                {"label": "Conversion Lift", "value": "3.2x"},
                {"label": "Launch Speed", "value": "14d"},
                {"label": "Validation", "value": "99.9%"},
            ],
        )
    return SectionSpec(
        id=slugify(kind),
        kind=kind,
        eyebrow="NEXT STEP",
        title="Contact",
        body=f"Start the next revenue-driving iteration with a clear brief and a fast response path.",
        cta_label=business.primary_cta,
        cta_href=business.cta_href,
        items=[
            f"Primary driver: {business.revenue_drivers[0]}",
            f"Trust signal: {business.trust_signals[0]}",
            f"Differentiator: {business.differentiators[0]}",
        ],
    )


def build_site_spec(prompt: str, prompt_embedding: object | None, max_sections: int) -> SiteSpec:
    brief = build_brief(prompt)
    business = build_business_spec(brief)
    ranked = rank_layouts(prompt_embedding, business.required_sections)
    section_order = ranked[: max_sections - 1]
    if "contact" not in section_order:
        section_order.append("contact")
    ordered_sections = ["hero", *[item for item in section_order if item != "hero"]]
    theme = PALETTES[brief.tone]
    sections = [section_from_kind(kind, brief, business) for kind in ordered_sections]
    return SiteSpec(
        title=brief.title,
        meta_description=brief.meta_description,
        site_type=brief.site_type,
        tone=brief.tone,
        theme=theme,
        business=business,
        sections=sections,
        interactions=InteractionSpec(),
        nav_links=build_nav_links(ordered_sections[1:]),
        footer_text=f"{brief.title} • Built with local AI orchestration",
        reasoning_trace=[
            f"Business focus: {business.conversion_goal}.",
            f"Revenue model: {business.monetization_model}.",
        ],
    )
