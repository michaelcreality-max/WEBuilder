export function VersionTimeline({
  releases,
  generations,
  onLoadRelease,
  onLoadGeneration,
  onRollbackRelease,
  onSelectDiff
}) {
  return (
    <section className="panel-card history-card">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">VERSION HISTORY</p>
          <h2>Releases and generations</h2>
        </div>
      </div>

      <div className="timeline-grid">
        <div>
          <h3>Releases</h3>
          <div className="timeline-list">
            {releases.map((release) => (
              <div key={release.id} className="timeline-item">
                <div>
                  <strong>{release.version_label}</strong>
                  <p>{release.changelog}</p>
                </div>
                <div className="timeline-actions">
                  <button className="ghost-button small" onClick={() => onLoadRelease(release)}>
                    Load
                  </button>
                  <button className="ghost-button small" onClick={() => onSelectDiff(release.diff_text || "")}>
                    Diff
                  </button>
                  <button className="ghost-button small" onClick={() => onRollbackRelease(release)}>
                    Roll back
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div>
          <h3>Generations</h3>
          <div className="timeline-list">
            {generations.map((generation) => (
              <div key={generation.id} className="timeline-item">
                <div>
                  <strong>{generation.mode}</strong>
                  <p>{generation.prompt}</p>
                </div>
                <div className="timeline-actions">
                  <button className="ghost-button small" onClick={() => onLoadGeneration(generation)}>
                    Load
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

