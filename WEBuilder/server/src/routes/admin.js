const express = require("express");
const { requireAuth } = require("../middleware/auth");
const { requireAdmin } = require("../middleware/requireAdmin");
const { wrapAsync } = require("../middleware/errorHandler");
const projectService = require("../services/projectService");
const { createProjectsRouter } = require("./projects");

function createAdminRouter(deps) {
  const router = express.Router();

  router.use(requireAuth);
  router.use(requireAdmin);

  router.get(
    "/projects",
    wrapAsync(async (req, res) => {
      const projects = await projectService.listProjects({ userId: req.user.id, isAdmin: true });
      res.json({ projects });
    })
  );

  router.get(
    "/projects/:projectId/versions",
    wrapAsync(async (req, res) => {
      const project = await projectService.getProject({
        projectId: req.params.projectId,
        userId: req.user.id,
        isAdmin: true
      });
      if (!project) {
        return res.status(404).json({ error: "Project not found." });
      }
      const history = await projectService.listProjectHistory(project.id);
      res.json({ project, ...history });
    })
  );

  const projectRoutes = createProjectsRouter(deps);
  router.use("/projects", projectRoutes);

  return router;
}

module.exports = {
  createAdminRouter
};

