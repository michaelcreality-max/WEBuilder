from app.models.arm import AdaptiveReasoningMachine
from app.schemas import GenerationMode
from app.services.specs import build_site_spec


def make_spec():
    spec = build_site_spec("Build a futuristic SaaS website", None, 5)
    spec.nav_links = []
    spec.meta_description = ""
    spec.sections = spec.sections[:1]
    return spec


def test_arm_repairs_navigation_and_viewport():
    arm = AdaptiveReasoningMachine(reasoning_steps=2, self_correction_steps=1)
    files, diagnostics, repaired_spec = arm.run(make_spec(), GenerationMode.REGULAR)
    assert repaired_spec.nav_links
    assert '<meta name="viewport"' in files["index.html"]
