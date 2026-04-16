import Editor from "@monaco-editor/react";

const FILES = ["index.html", "styles.css", "script.js"];

export function CodeEditorPanel({ files, activeFile, onSelectFile, onChangeFile }) {
  const language = activeFile.endsWith(".html") ? "html" : activeFile.endsWith(".css") ? "css" : "javascript";

  return (
    <section className="panel-card editor-card">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">CODE VIEW</p>
          <h2>Generated artifacts</h2>
        </div>
      </div>
      <div className="tab-row">
        {FILES.map((filename) => (
          <button
            key={filename}
            className={`tab-button ${activeFile === filename ? "is-active" : ""}`}
            onClick={() => onSelectFile(filename)}
          >
            {filename}
          </button>
        ))}
      </div>
      <div className="editor-frame">
        <Editor
          height="100%"
          language={language}
          theme="vs-dark"
          value={files[activeFile] || ""}
          onChange={(value) => onChangeFile(activeFile, value || "")}
          options={{
            minimap: { enabled: false },
            fontSize: 14,
            wordWrap: "on",
            scrollBeyondLastLine: false
          }}
        />
      </div>
    </section>
  );
}

