const MODES = [
  { id: "agentic", label: "Agentic", description: "Multi-agent layout, style, logic, and validation." },
  { id: "regular", label: "Regular", description: "Deeper reasoning with correction-first behavior." },
  { id: "efficiency", label: "Efficiency", description: "Fastest local generation with validation pass." }
];

export function PromptPanel({
  prompt,
  mode,
  status,
  changelog,
  isAdmin,
  onPromptChange,
  onModeChange,
  onGenerate,
  onDeploy,
  onChangelogChange
}) {
  return (
    <section className="panel-card">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">PROMPT STUDIO</p>
          <h2>Describe the site you want to build.</h2>
        </div>
        <span className="status-pill">{status || "Idle"}</span>
      </div>

      <textarea
        className="text-area"
        value={prompt}
        onChange={(event) => onPromptChange(event.target.value)}
        placeholder="Example: Build a bold SaaS landing page for a workflow automation startup with pricing, FAQ, and a strong enterprise CTA."
      />

      <div className="mode-grid">
        {MODES.map((item) => (
          <button
            key={item.id}
            className={`mode-card ${mode === item.id ? "is-active" : ""}`}
            onClick={() => onModeChange(item.id)}
          >
            <strong>{item.label}</strong>
            <span>{item.description}</span>
          </button>
        ))}
      </div>

      {isAdmin && (
        <textarea
          className="text-area compact"
          value={changelog}
          onChange={(event) => onChangelogChange(event.target.value)}
          placeholder="Release changelog for the next publish"
        />
      )}

      <div className="action-row">
        <button className="action-button" onClick={onGenerate}>
          Generate
        </button>
        <button className="ghost-button" onClick={onDeploy}>
          {isAdmin ? "Publish Version" : "Deploy"}
        </button>
      </div>
    </section>
  );
}

