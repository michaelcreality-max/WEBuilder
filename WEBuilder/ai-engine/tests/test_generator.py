import asyncio

from app.schemas import GenerateRequest, GenerationMode
from app.services.generator import LocalGenerationEngine


def test_generation_modes_produce_files():
    engine = LocalGenerationEngine()
    for mode in GenerationMode:
        response = asyncio.run(
            engine.generate(
                GenerateRequest(prompt="Build a bold SaaS landing page with pricing and FAQ", mode=mode, max_sections=6)
            )
        )
        assert "index.html" in response.files
        assert "styles.css" in response.files
        assert "script.js" in response.files
        assert response.spec.sections
        assert response.spec.business.primary_cta
        assert "website_quality" in response.evaluation
