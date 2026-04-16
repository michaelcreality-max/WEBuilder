const express = require("express");
const cors = require("cors");
const helmet = require("helmet");
const morgan = require("morgan");
const path = require("path");
const config = require("./config");
const { errorHandler } = require("./middleware/errorHandler");
const authRoutes = require("./routes/auth");
const { createProjectsRouter } = require("./routes/projects");
const { createAdminRouter } = require("./routes/admin");
const { createHealthRouter } = require("./routes/health");
const { createDeployRouter } = require("./routes/deploy");

function createApp(deps) {
  const app = express();

  app.use(helmet({ contentSecurityPolicy: false }));
  app.use(
    cors({
      origin: config.corsOrigin,
      credentials: false
    })
  );
  app.use(express.json({ limit: "5mb" }));
  app.use(morgan("dev"));

  app.use("/api/auth", authRoutes);
  app.use("/api/projects", createProjectsRouter(deps));
  app.use("/api/admin", createAdminRouter(deps));
  app.use("/health", createHealthRouter(deps.aiGateway));
  app.use(config.selfHostedDeployRoute, createDeployRouter());

  app.use(errorHandler);

  return app;
}

module.exports = {
  createApp
};

