const express = require("express");
const { requireAuth } = require("../middleware/auth");
const { wrapAsync } = require("../middleware/errorHandler");
const projectService = require("../services/projectService");
const { writeSnapshot, readSnapshot } = require("../services/fileStorage");
const { nextVersionLabel, buildUnifiedDiff } = require("../services/versioningService");

function createProjectsRouter({ aiGateway, deploymentService, hub }) {
  const router = express.Router();

  router.use(requireAuth);

  router.get(
    "/",
    wrapAsync(async (req, res) => {
      const projects = await projectService.listProjects({ userId: req.user.id, isAdmin: req.user.isAdmin });
      res.json({ projects });
    })
  );

  router.post(
    "/",
    wrapAsync(async (req, res) => {
      const { name, description } = req.body;
      if (!name || !String(name).trim()) {
        return res.status(400).json({ error: "Project name is required." });
      }
      const project = await projectService.createProject({ userId: req.user.id, name, description });
      res.status(201).json({ project });
    })
  );

  router.get(
    "/:projectId",
    wrapAsync(async (req, res) => {
      const project = await projectService.getProject({
        projectId: req.params.projectId,
        userId: req.user.id,
        isAdmin: req.user.isAdmin
      });
      if (!project) {
        return res.status(404).json({ error: "Project not found." });
      }
      const history = await projectService.listProjectHistory(project.id);
      res.json({ project, ...history });
    })
  );

  router.post(
    "/:projectId/generate",
    wrapAsync(async (req, res) => {
      const project = await projectService.getProject({
        projectId: req.params.projectId,
        userId: req.user.id,
        isAdmin: req.user.isAdmin
      });
      if (!project) {
        return res.status(404).json({ error: "Project not found." });
      }

      const mode = req.body.mode || "regular";
      const prompt = String(req.body.prompt || "").trim();
      if (!prompt) {
        return res.status(400).json({ error: "Prompt is required." });
      }
      const maxSections = Number(req.body.maxSections || 6);
      const generation = await projectService.createGeneration({
        projectId: project.id,
        userId: req.user.id,
        prompt,
        mode
      });

      res.status(202).json({ generationId: generation.id });

      void (async () => {
        await projectService.markGenerationRunning(generation.id);
        const room = hub.channelKey(req.user.id, project.id);
        const aggregatedFiles = {};
        let finalPayload = null;

        try {
          await aiGateway.streamGeneration({ prompt, mode, maxSections, project_context: { projectId: project.id } }, async (event) => {
            if (event.type === "delta" && event.file) {
              aggregatedFiles[event.file] = (aggregatedFiles[event.file] || "") + event.chunk;
            }
            if (event.type === "complete") {
              finalPayload = event;
            }
            hub.broadcast(room, { ...event, generationId: generation.id });
          });

          const files = finalPayload?.files || aggregatedFiles;
          const snapshotPath = await writeSnapshot({
            ownerId: project.user_id,
            projectId: project.id,
            bucket: "generations",
            snapshotId: generation.id,
            files
          });

          await projectService.markGenerationSucceeded({
            generationId: generation.id,
            snapshotPath,
            spec: finalPayload?.spec || {},
            diagnostics: finalPayload?.diagnostics || []
          });

          hub.broadcast(room, {
            type: "persisted",
            generationId: generation.id,
            files,
            snapshotPath
          });
        } catch (error) {
          await projectService.markGenerationFailed({
            generationId: generation.id,
            errorMessage: error.message
          });
          hub.broadcast(room, {
            type: "error",
            generationId: generation.id,
            message: error.message
          });
        }
      })();

      return undefined;
    })
  );

  router.get(
    "/:projectId/generations/:generationId/files",
    wrapAsync(async (req, res) => {
      const project = await projectService.getProject({
        projectId: req.params.projectId,
        userId: req.user.id,
        isAdmin: req.user.isAdmin
      });
      if (!project) {
        return res.status(404).json({ error: "Project not found." });
      }
      const generation = await projectService.getGeneration(project.id, req.params.generationId);
      if (!generation || !generation.snapshot_path) {
        return res.status(404).json({ error: "Generation snapshot not found." });
      }
      const files = await readSnapshot(generation.snapshot_path);
      res.json({ files, generation });
    })
  );

  router.get(
    "/:projectId/releases/:releaseId/files",
    wrapAsync(async (req, res) => {
      const project = await projectService.getProject({
        projectId: req.params.projectId,
        userId: req.user.id,
        isAdmin: req.user.isAdmin
      });
      if (!project) {
        return res.status(404).json({ error: "Project not found." });
      }
      const release = await projectService.getRelease(project.id, req.params.releaseId);
      if (!release || !release.snapshot_path) {
        return res.status(404).json({ error: "Release snapshot not found." });
      }
      const files = await readSnapshot(release.snapshot_path);
      res.json({ files, release });
    })
  );

  router.post(
    "/:projectId/deploy",
    wrapAsync(async (req, res) => {
      const project = await projectService.getProject({
        projectId: req.params.projectId,
        userId: req.user.id,
        isAdmin: req.user.isAdmin
      });
      if (!project) {
        return res.status(404).json({ error: "Project not found." });
      }

      let files;
      let sourceGenerationId = null;
      if (req.body.generationId) {
        const generation = await projectService.getGeneration(project.id, req.body.generationId);
        if (!generation || !generation.snapshot_path) {
          return res.status(404).json({ error: "Generation not found." });
        }
        files = await readSnapshot(generation.snapshot_path);
        sourceGenerationId = generation.id;
      } else if (req.body.files) {
        files = req.body.files;
      } else {
        return res.status(400).json({ error: "A generationId or files payload is required." });
      }

      const liveRelease = await projectService.getLiveRelease(project.id);
      const previousFiles = liveRelease?.snapshot_path ? await readSnapshot(liveRelease.snapshot_path) : {};
      const versionLabel = nextVersionLabel(liveRelease?.version_label);
      const diffText = buildUnifiedDiff(previousFiles, files);
      const deployment = await deploymentService.deploy({
        ownerId: project.user_id,
        projectId: project.id,
        releaseId: null,
        versionLabel,
        files
      });
      const snapshotPath = await writeSnapshot({
        ownerId: project.user_id,
        projectId: project.id,
        bucket: "releases",
        snapshotId: versionLabel,
        files
      });

      const release = await projectService.createRelease({
        projectId: project.id,
        createdBy: req.user.id,
        versionLabel,
        changelog: req.body.changelog || "User-initiated publish",
        diffText,
        snapshotPath,
        deployedUrl: deployment.url,
        sourceGenerationId
      });

      res.status(201).json({ release, deployment });
    })
  );

  router.post(
    "/:projectId/releases/:releaseId/rollback",
    wrapAsync(async (req, res) => {
      const project = await projectService.getProject({
        projectId: req.params.projectId,
        userId: req.user.id,
        isAdmin: req.user.isAdmin
      });
      if (!project) {
        return res.status(404).json({ error: "Project not found." });
      }

      const releaseToRestore = await projectService.getRelease(project.id, req.params.releaseId);
      if (!releaseToRestore || !releaseToRestore.snapshot_path) {
        return res.status(404).json({ error: "Release to restore not found." });
      }
      const files = await readSnapshot(releaseToRestore.snapshot_path);
      const liveRelease = await projectService.getLiveRelease(project.id);
      const previousFiles = liveRelease?.snapshot_path ? await readSnapshot(liveRelease.snapshot_path) : {};
      const versionLabel = nextVersionLabel(liveRelease?.version_label);
      const diffText = buildUnifiedDiff(previousFiles, files);
      const deployment = await deploymentService.deploy({
        ownerId: project.user_id,
        projectId: project.id,
        releaseId: req.params.releaseId,
        versionLabel,
        files
      });
      const snapshotPath = await writeSnapshot({
        ownerId: project.user_id,
        projectId: project.id,
        bucket: "releases",
        snapshotId: versionLabel,
        files
      });
      const release = await projectService.createRelease({
        projectId: project.id,
        createdBy: req.user.id,
        versionLabel,
        changelog: req.body.changelog || `Rollback to ${releaseToRestore.version_label}`,
        diffText,
        snapshotPath,
        deployedUrl: deployment.url,
        sourceGenerationId: releaseToRestore.source_generation_id,
        restoredFromReleaseId: releaseToRestore.id
      });
      res.status(201).json({ release, deployment });
    })
  );

  return router;
}

module.exports = {
  createProjectsRouter
};
