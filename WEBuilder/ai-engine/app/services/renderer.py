from __future__ import annotations

from html import escape

from app.schemas import SectionSpec, SiteSpec
from app.utils import delimiters_balanced


def _render_nav(spec: SiteSpec) -> str:
    links = "".join(
        f'<a href="{escape(link["href"])}">{escape(link["label"])}</a>'
        for link in spec.nav_links
    )
    return f"""
    <header class="site-header" id="top">
      <div class="shell header-shell">
        <div class="brand-mark">{escape(spec.title[:2].upper())}</div>
        <nav>{links}</nav>
        <a class="button button-ghost" href="#contact">Publish</a>
      </div>
    </header>
    """


def _render_metrics(section: SectionSpec) -> str:
    if not section.metrics:
        return ""
    cards = "".join(
        f"""
        <div class="metric-card">
          <strong>{escape(metric["value"])}</strong>
          <span>{escape(metric["label"])}</span>
        </div>
        """
        for metric in section.metrics
    )
    return f'<div class="metric-grid">{cards}</div>'


def _render_items(section: SectionSpec) -> str:
    if not section.items:
        return ""
    items = "".join(f"<li>{escape(item)}</li>" for item in section.items)
    return f"<ul class=\"stack-list\">{items}</ul>"


def _render_section(section: SectionSpec) -> str:
    cta = ""
    if section.cta_label and section.cta_href:
        cta = f'<a class="button" href="{escape(section.cta_href)}">{escape(section.cta_label)}</a>'
    faq_attrs = ' data-faq="true"' if section.kind == "faq" else ""
    return f"""
    <section class="panel panel-{escape(section.kind)}" id="{escape(section.id)}"{faq_attrs}>
      <div class="eyebrow">{escape(section.eyebrow)}</div>
      <div class="section-copy">
        <h2>{escape(section.title)}</h2>
        <p>{escape(section.body)}</p>
        {cta}
      </div>
      {_render_metrics(section)}
      {_render_items(section)}
    </section>
    """


def render_html(spec: SiteSpec) -> str:
    sections = "".join(_render_section(section) for section in spec.sections)
    return f"""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="description" content="{escape(spec.meta_description)}" />
    <title>{escape(spec.title)}</title>
    <link rel="stylesheet" href="./styles.css" />
  </head>
  <body>
    {_render_nav(spec)}
    <main class="shell site-shell">
      {sections}
    </main>
    <footer class="site-footer">
      <div class="shell footer-shell">
        <p>{escape(spec.footer_text)}</p>
        <a href="#top">Back to top</a>
      </div>
    </footer>
    <script src="./script.js"></script>
  </body>
</html>
"""


def render_css(spec: SiteSpec) -> str:
    theme = spec.theme
    return f""":root {{
  --accent: {theme.accent};
  --accent-alt: {theme.accent_alt};
  --background: {theme.background};
  --surface: {theme.surface};
  --text: {theme.text};
  --muted: {theme.muted};
  --radius: {theme.radius};
  --shadow: {theme.shadow};
  --font-family: {theme.font_family};
}}

* {{
  box-sizing: border-box;
}}

html {{
  scroll-behavior: smooth;
}}

body {{
  margin: 0;
  min-height: 100vh;
  font-family: var(--font-family);
  color: var(--text);
  background:
    radial-gradient(circle at top left, color-mix(in srgb, var(--accent) 24%, transparent), transparent 35%),
    radial-gradient(circle at top right, color-mix(in srgb, var(--accent-alt) 18%, transparent), transparent 32%),
    linear-gradient(180deg, var(--background), color-mix(in srgb, var(--background) 88%, #000 12%));
}}

a {{
  color: inherit;
  text-decoration: none;
}}

.shell {{
  width: min(1120px, calc(100vw - 32px));
  margin: 0 auto;
}}

.site-header {{
  position: sticky;
  top: 0;
  z-index: 20;
  backdrop-filter: blur(16px);
  background: color-mix(in srgb, var(--background) 80%, transparent);
  border-bottom: 1px solid color-mix(in srgb, var(--muted) 22%, transparent);
}}

.header-shell,
.footer-shell {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 18px 0;
}}

.brand-mark {{
  width: 48px;
  height: 48px;
  display: grid;
  place-items: center;
  border-radius: 16px;
  background: linear-gradient(135deg, var(--accent), var(--accent-alt));
  color: #ffffff;
  font-weight: 700;
}}

nav {{
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  color: var(--muted);
}}

.site-shell {{
  padding: 56px 0 72px;
  display: grid;
  gap: 24px;
}}

.panel {{
  position: relative;
  overflow: hidden;
  background: color-mix(in srgb, var(--surface) 94%, transparent);
  border: 1px solid color-mix(in srgb, var(--muted) 18%, transparent);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
  padding: 28px;
}}

.panel::after {{
  content: "";
  position: absolute;
  inset: 0;
  pointer-events: none;
  background: linear-gradient(135deg, color-mix(in srgb, var(--accent) 10%, transparent), transparent 36%);
}}

.panel-hero {{
  padding: 40px 32px;
}}

.eyebrow {{
  display: inline-flex;
  margin-bottom: 14px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  font-size: 12px;
  font-weight: 700;
  color: var(--accent-alt);
}}

.section-copy {{
  display: grid;
  gap: 14px;
  max-width: 760px;
}}

h2 {{
  margin: 0;
  font-size: clamp(32px, 6vw, 64px);
  line-height: 0.98;
}}

p,
li,
span {{
  font-size: 16px;
  line-height: 1.7;
  color: var(--muted);
}}

.button {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 14px 20px;
  border-radius: 999px;
  border: none;
  background: linear-gradient(135deg, var(--accent), var(--accent-alt));
  color: #ffffff;
  font-weight: 700;
  cursor: pointer;
  transition: transform 160ms ease, box-shadow 160ms ease;
  box-shadow: 0 12px 30px color-mix(in srgb, var(--accent) 30%, transparent);
}}

.button-ghost {{
  background: transparent;
  color: var(--text);
  border: 1px solid color-mix(in srgb, var(--muted) 20%, transparent);
  box-shadow: none;
}}

.button:hover {{
  transform: translateY(-1px);
}}

.metric-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
  gap: 14px;
  margin-top: 22px;
}}

.metric-card,
.stack-list li {{
  padding: 16px;
  border-radius: 18px;
  background: color-mix(in srgb, var(--background) 76%, var(--surface));
  border: 1px solid color-mix(in srgb, var(--muted) 16%, transparent);
}}

.metric-card strong {{
  display: block;
  margin-bottom: 4px;
  font-size: 28px;
  color: var(--text);
}}

.stack-list {{
  display: grid;
  gap: 12px;
  padding: 0;
  list-style: none;
  margin: 22px 0 0;
}}

.site-footer {{
  padding: 0 0 40px;
}}

[data-reveal] {{
  opacity: 0;
  transform: translateY(16px);
  transition: opacity 260ms ease, transform 260ms ease;
}}

[data-reveal].is-visible {{
  opacity: 1;
  transform: translateY(0);
}}

@media (max-width: 720px) {{
  .header-shell,
  .footer-shell {{
    flex-direction: column;
    align-items: flex-start;
  }}

  nav {{
    gap: 10px 14px;
  }}

  .panel {{
    padding: 22px;
  }}
}}
"""


def render_js(spec: SiteSpec) -> str:  # noqa: ARG001 - the signature mirrors the other renderers
    return """const revealNodes = document.querySelectorAll('.panel');
revealNodes.forEach((node, index) => {
  node.setAttribute('data-reveal', 'true');
  node.style.transitionDelay = `${index * 60}ms`;
});

const observer = new IntersectionObserver((entries) => {
  entries.forEach((entry) => {
    if (entry.isIntersecting) {
      entry.target.classList.add('is-visible');
      observer.unobserve(entry.target);
    }
  });
}, { threshold: 0.16 });

revealNodes.forEach((node) => observer.observe(node));

document.querySelectorAll('a[href^="#"]').forEach((anchor) => {
  anchor.addEventListener('click', (event) => {
    const href = anchor.getAttribute('href');
    if (!href || href === '#') {
      return;
    }
    const target = document.querySelector(href);
    if (!target) {
      return;
    }
    event.preventDefault();
    target.scrollIntoView({ behavior: 'smooth', block: 'start' });
  });
});

document.querySelectorAll('[data-faq="true"] .stack-list li').forEach((item) => {
  item.style.cursor = 'pointer';
  item.addEventListener('click', () => {
    item.classList.toggle('is-open');
    item.style.color = item.classList.contains('is-open') ? 'var(--text)' : 'var(--muted)';
  });
});

const glowTarget = document.querySelector('.panel-hero');
if (glowTarget) {
  let raf = 0;
  window.addEventListener('pointermove', (event) => {
    cancelAnimationFrame(raf);
    raf = requestAnimationFrame(() => {
      const x = (event.clientX / window.innerWidth) * 100;
      const y = (event.clientY / window.innerHeight) * 100;
      glowTarget.style.background = `
        radial-gradient(circle at ${x}% ${y}%, color-mix(in srgb, var(--accent) 18%, transparent), transparent 28%),
        color-mix(in srgb, var(--surface) 94%, transparent)
      `;
    });
  });
}
"""


def render_site(spec: SiteSpec) -> dict[str, str]:
    return {
        "index.html": render_html(spec),
        "styles.css": render_css(spec),
        "script.js": render_js(spec),
    }


def validate_files(files: dict[str, str]) -> list[str]:
    diagnostics: list[str] = []
    html = files.get("index.html", "")
    css = files.get("styles.css", "")
    javascript = files.get("script.js", "")

    if "<!DOCTYPE html>" not in html or "<main" not in html or "</html>" not in html:
        diagnostics.append("HTML scaffold is incomplete.")
    if '<meta name="viewport"' not in html:
        diagnostics.append("Viewport metadata is missing.")
    if not delimiters_balanced(css, [("{", "}")]):
        diagnostics.append("CSS braces are unbalanced.")
    if not delimiters_balanced(javascript, [("{", "}"), ("(", ")"), ("[", "]")]):
        diagnostics.append("JavaScript delimiters are unbalanced.")
    if "script.js" not in html:
        diagnostics.append("HTML does not load the generated script.")
    return diagnostics


def repair_files(files: dict[str, str]) -> dict[str, str]:
    html = files["index.html"]
    if '<meta name="viewport"' not in html:
        html = html.replace(
            '<meta charset="UTF-8" />',
            '<meta charset="UTF-8" />\n    <meta name="viewport" content="width=device-width, initial-scale=1.0" />',
        )
    files["index.html"] = html
    return files
