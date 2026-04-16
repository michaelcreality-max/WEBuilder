import Editor from "@monaco-editor/react";

export function DiffViewer({ diffText }) {
  return (
    <section className="panel-card diff-card">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">DIFF VIEWER</p>
          <h2>Release delta</h2>
        </div>
      </div>
      <div className="editor-frame diff-frame">
        <Editor
          height="100%"
          language="diff"
          theme="vs-dark"
          value={diffText || "Select a release to inspect its diff."}
          options={{
            readOnly: true,
            minimap: { enabled: false },
            wordWrap: "on",
            scrollBeyondLastLine: false
          }}
        />
      </div>
    </section>
  );
}

