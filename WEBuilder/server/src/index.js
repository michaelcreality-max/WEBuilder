const http = require("http");
const config = require("./config");
const { runMigrations } = require("./migrate");
const { ensureDir } = require("./services/fileStorage");
const { DeploymentService } = require("./services/deploymentService");
const { AiGateway } = require("./services/aiGateway");
const { WebSocketHub } = require("./websocket/hub");
const { createApp } = require("./app");

async function start() {
  await ensureDir(config.storageRoot);
  await ensureDir(config.deployOutputRoot);
  await ensureDir(config.railwayStaticOutputDir);

  if (config.autoMigrate) {
    await runMigrations();
  }

  const aiGateway = new AiGateway();
  const deploymentService = new DeploymentService();
  const hub = new WebSocketHub();

  const app = createApp({
    aiGateway,
    deploymentService,
    hub
  });

  const server = http.createServer(app);
  hub.attach(server);

  server.listen(config.port, () => {
    console.log(`WEBuilder server listening on port ${config.port}`);
  });

  const shutdown = () => {
    server.close(() => process.exit(0));
  };

  process.on("SIGINT", shutdown);
  process.on("SIGTERM", shutdown);
}

start().catch((error) => {
  console.error(error);
  process.exit(1);
});
