import { useEffect, useState } from "react";
import { api } from "../api";
import { useSocket } from "../hooks/useSocket";
import { ProjectSidebar } from "./ProjectSidebar";
import { PromptPanel } from "./PromptPanel";
import { CodeEditorPanel } from "./CodeEditorPanel";
import { PreviewPanel } from "./PreviewPanel";
import { VersionTimeline } from "./VersionTimeline";
import { DiffViewer } from "./DiffViewer";

const EMPTY_FILES = {
  "index.html": "",
  "styles.css": "",
  "script.js": ""
};

export function BuilderWorkspace({ user, adminMode = false }) {
  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState("");
  const [projectDetail, setProjectDetail] = useState(null);
  const [prompt, setPrompt] = useState("Build a bold SaaS landing page with pricing, FAQ, and a confident CTA.");
  const [mode, setMode] = useState("agentic");
  const [status, setStatus] = useState("Idle");
  const [files, setFiles] = useState(EMPTY_FILES);
  const [activeFile, setActiveFile] = useState("index.html");
  const [diffText, setDiffText] = useState("");
  const [changelog, setChangelog] = useState("Release from the builder dashboard");
  const [deployedUrl, setDeployedUrl] = useState("");
  const [latestGenerationId, setLatestGenerationId] = useState("");

  async function loadProjects() {
    const response = adminMode ? await api.listAdminProjects() : await api.listProjects();
    setProjects(response.projects);
    if (!selectedProjectId && response.projects[0]) {
      setSelectedProjectId(response.projects[0].id);
    }
  }

  async function loadProject(projectId) {
    if (!projectId) {
      return;
    }
    const response = adminMode ? await api.getAdminVersions(projectId) : await api.getProject(projectId);
    setProjectDetail(response);
    setDeployedUrl(response.releases?.[0]?.deployed_url || "");
    if (response.releases?.[0]) {
      const releasePayload = await api.getReleaseFiles(projectId, response.releases[0].id);
      setFiles(releasePayload.files);
      setLatestGenerationId(response.releases[0].source_generation_id || "");
    } else if (response.generations?.[0]) {
      const generationPayload = await api.getGenerationFiles(projectId, response.generations[0].id);
      setFiles(generationPayload.files);
      setLatestGenerationId(response.generations[0].id);
    } else {
      setFiles(EMPTY_FILES);
      setLatestGenerationId("");
    }
  }

  useEffect(() => {
    loadProjects().catch((error) => setStatus(error.message));
  }, []);

  useEffect(() => {
    if (selectedProjectId) {
      loadProject(selectedProjectId).catch((error) => setStatus(error.message));
    }
  }, [selectedProjectId, adminMode]);

  useSocket({
    enabled: Boolean(selectedProjectId),
    projectId: selectedProjectId,
    onMessage: (payload) => {
      if (payload.type === "status") {
        setStatus(payload.message);
      }
      if (payload.type === "delta" && payload.file) {
        setFiles((current) => ({
          ...current,
          [payload.file]: (current[payload.file] || "") + (payload.chunk || "")
        }));
      }
      if (payload.type === "complete") {
        setStatus(payload.message || "Generation complete");
      }
      if (payload.type === "persisted") {
        setLatestGenerationId(payload.generationId);
        loadProject(selectedProjectId).catch(() => undefined);
      }
      if (payload.type === "error") {
        setStatus(payload.message || "Generation failed");
      }
    }
  });

  async function handleCreateProject(payload) {
    const response = await api.createProject(payload);
    await loadProjects();
    setSelectedProjectId(response.project.id);
  }

  async function handleGenerate() {
    if (!selectedProjectId) {
      return;
    }
    setFiles(EMPTY_FILES);
    setLatestGenerationId("");
    setStatus("Queued");
    if (adminMode) {
      await api.startAdminGeneration(selectedProjectId, { prompt, mode, maxSections: 6 });
    } else {
      await api.startGeneration(selectedProjectId, { prompt, mode, maxSections: 6 });
    }
  }

  async function handleDeploy() {
    if (!selectedProjectId) {
      return;
    }
    const payload = latestGenerationId
      ? { generationId: latestGenerationId, changelog }
      : { files, changelog };
    const response = adminMode
      ? await api.publishAdminProject(selectedProjectId, payload)
      : await api.deployProject(selectedProjectId, payload);
    setDeployedUrl(response.deployment.url);
    setDiffText(response.release.diff_text || "");
    setStatus(`Published ${response.release.version_label}`);
    await loadProject(selectedProjectId);
  }

  async function handleLoadGeneration(generation) {
    const response = await api.getGenerationFiles(selectedProjectId, generation.id);
    setFiles(response.files);
    setLatestGenerationId(generation.id);
  }

  async function handleLoadRelease(release) {
    const response = await api.getReleaseFiles(selectedProjectId, release.id);
    setFiles(response.files);
    setDeployedUrl(release.deployed_url || "");
  }

  async function handleRollbackRelease(release) {
    const response = adminMode
      ? await api.rollbackAdminRelease(selectedProjectId, release.id, { changelog: `Rollback to ${release.version_label}` })
      : await api.rollbackRelease(selectedProjectId, release.id, { changelog: `Rollback to ${release.version_label}` });
    setDiffText(response.release.diff_text || "");
    setDeployedUrl(response.deployment.url);
    await loadProject(selectedProjectId);
  }

  return (
    <div className="app-layout">
      <ProjectSidebar
        user={user}
        projects={projects}
        selectedProjectId={selectedProjectId}
        onSelect={setSelectedProjectId}
        onCreate={handleCreateProject}
        isAdmin={adminMode}
      />

      <main className="workspace-grid">
        <PromptPanel
          prompt={prompt}
          mode={mode}
          status={status}
          changelog={changelog}
          isAdmin={adminMode}
          onPromptChange={setPrompt}
          onModeChange={setMode}
          onGenerate={handleGenerate}
          onDeploy={handleDeploy}
          onChangelogChange={setChangelog}
        />

        <CodeEditorPanel
          files={files}
          activeFile={activeFile}
          onSelectFile={setActiveFile}
          onChangeFile={(filename, content) =>
            setFiles((current) => ({
              ...current,
              [filename]: content
            }))
          }
        />

        <PreviewPanel files={files} deployedUrl={deployedUrl} />

        <VersionTimeline
          releases={projectDetail?.releases || []}
          generations={projectDetail?.generations || []}
          onLoadRelease={handleLoadRelease}
          onLoadGeneration={handleLoadGeneration}
          onRollbackRelease={handleRollbackRelease}
          onSelectDiff={setDiffText}
        />

        <DiffViewer diffText={diffText} />
      </main>
    </div>
  );
}
