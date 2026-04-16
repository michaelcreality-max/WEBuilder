from app.schemas import GenerationMode
from app.services.evaluator import evaluate_site_output
from app.services.renderer import render_site
from app.services.specs import build_site_spec


def test_evaluator_scores_conversion_and_compliance():
    spec = build_site_spec("Build a SaaS website with pricing, FAQ, testimonials, and demo CTA", None, 6)
    files = render_site(spec)
    evaluation = evaluate_site_output(files, spec, GenerationMode.REGULAR)
    assert evaluation["website_quality"] > 0.5
    assert evaluation["conversion_score"] > 0.5
    assert "checks" in evaluation

