const fs = require("fs/promises");
const path = require("path");
const { describe, it, expect, beforeEach } = require("vitest");
const config = require("../src/config");
const { DeploymentService } = require("../src/services/deploymentService");

describe("deploymentService", () => {
  const service = new DeploymentService();
  const projectId = "project-1";
  const files = {
    "index.html": "<!doctype html><html><body>Hello</body></html>",
    "styles.css": "body{margin:0;}",
    "script.js": "console.log('hi');"
  };

  beforeEach(async () => {
    await fs.rm(path.join(config.deployOutputRoot, projectId), { recursive: true, force: true });
  });

  it("writes self-hosted deployments to disk", async () => {
    const deployment = await service.deploySelfHosted({ projectId, versionLabel: "V1.0", files });
    const html = await fs.readFile(path.join(config.deployOutputRoot, projectId, "current", "index.html"), "utf8");
    expect(html).toContain("Hello");
    expect(deployment.url).toContain(`/published/${projectId}/current/`);
  });
});
