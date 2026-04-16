function buildPreviewDocument(files) {
  const html = files["index.html"] || "<!doctype html><html><body><p>Preview will appear here.</p></body></html>";
  const css = files["styles.css"] || "";
  const js = files["script.js"] || "";

  return html
    .replace(/<link rel="stylesheet" href="\.\/styles\.css" \/>/, `<style>${css}</style>`)
    .replace(/<script src="\.\/script\.js"><\/script>/, `<script>${js}<\/script>`);
}

export function PreviewPanel({ files, deployedUrl }) {
  return (
    <section className="panel-card preview-card">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">LIVE PREVIEW</p>
          <h2>Rendered website</h2>
        </div>
        {deployedUrl ? (
          <a className="ghost-button linkish" href={deployedUrl} target="_blank" rel="noreferrer">
            Open deployed site
          </a>
        ) : null}
      </div>
      <div className="preview-frame">
        <iframe title="Generated preview" srcDoc={buildPreviewDocument(files)} />
      </div>
    </section>
  );
}

