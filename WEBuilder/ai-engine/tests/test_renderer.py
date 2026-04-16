from app.services.specs import build_site_spec
from app.services.renderer import render_site, validate_files


def make_spec():
    return build_site_spec("Build a minimal SaaS landing page with pricing and FAQ", None, 6)


def test_render_site_produces_all_assets():
    files = render_site(make_spec())
    assert set(files) == {"index.html", "styles.css", "script.js"}
    assert "<!DOCTYPE html>" in files["index.html"]
    assert ":root" in files["styles.css"]
    assert "IntersectionObserver" in files["script.js"]


def test_rendered_assets_are_valid():
    files = render_site(make_spec())
    assert validate_files(files) == []
