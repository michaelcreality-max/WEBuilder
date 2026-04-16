const fs = require("fs/promises");
const path = require("path");
const { PassThrough } = require("stream");
const archiver = require("archiver");
const config = require("../config");
const { ensureDir, writeSnapshot } = require("./fileStorage");

async function zipFiles(files) {
  return new Promise((resolve, reject) => {
    const archive = archiver("zip", { zlib: { level: 9 } });
    const stream = new PassThrough();
    const chunks = [];
    stream.on("data", (chunk) => chunks.push(chunk));
    stream.on("error", reject);
    stream.on("end", () => resolve(Buffer.concat(chunks)));
    archive.on("error", reject);
    archive.pipe(stream);
    for (const [filename, content] of Object.entries(files)) {
      archive.append(content, { name: filename });
    }
    const finalized = archive.finalize();
    if (finalized && typeof finalized.catch === "function") {
      finalized.catch(reject);
    }
  });
}

class DeploymentService {
  async deploy({ ownerId, projectId, releaseId, versionLabel, files }) {
    if (config.deployTarget === "netlify_api") {
      return this.deployToNetlify({ files });
    }
    if (config.deployTarget === "railway_static") {
      return this.deployToRailwayStatic({ projectId, versionLabel, files });
    }
    return this.deploySelfHosted({ projectId, versionLabel, files });
  }

  async deploySelfHosted({ projectId, versionLabel, files }) {
    const currentDir = path.join(config.deployOutputRoot, projectId, "current");
    const versionDir = path.join(config.deployOutputRoot, projectId, versionLabel);
    await ensureDir(currentDir);
    await ensureDir(versionDir);
    await Promise.all(
      Object.entries(files).flatMap(([filename, content]) => [
        fs.writeFile(path.join(currentDir, filename), content, "utf8"),
        fs.writeFile(path.join(versionDir, filename), content, "utf8")
      ])
    );
    return {
      provider: "self_hosted",
      url: `${config.publicBaseUrl}${config.selfHostedDeployRoute}/${projectId}/current/`,
      targetPath: currentDir
    };
  }

  async deployToRailwayStatic({ projectId, versionLabel, files }) {
    const currentDir = path.join(config.railwayStaticOutputDir, projectId, "current");
    const versionDir = path.join(config.railwayStaticOutputDir, projectId, versionLabel);
    await ensureDir(currentDir);
    await ensureDir(versionDir);
    await Promise.all(
      Object.entries(files).flatMap(([filename, content]) => [
        fs.writeFile(path.join(currentDir, filename), content, "utf8"),
        fs.writeFile(path.join(versionDir, filename), content, "utf8")
      ])
    );
    const url = config.railwayPublicDomain
      ? `https://${config.railwayPublicDomain}/${projectId}/current/`
      : currentDir;
    return {
      provider: "railway_static",
      url,
      targetPath: currentDir
    };
  }

  async deployToNetlify({ files }) {
    if (!config.netlifySiteId || !config.netlifyAuthToken) {
      throw new Error("NETLIFY_SITE_ID and NETLIFY_AUTH_TOKEN are required for netlify_api deployments.");
    }
    const zipBuffer = await zipFiles(files);
    const response = await fetch(`https://api.netlify.com/api/v1/sites/${config.netlifySiteId}/deploys?production=true`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${config.netlifyAuthToken}`,
        "Content-Type": "application/zip"
      },
      body: zipBuffer
    });
    if (!response.ok) {
      const body = await response.text();
      throw new Error(`Netlify deployment failed: ${response.status} ${body}`);
    }
    const payload = await response.json();
    return {
      provider: "netlify_api",
      url: payload.ssl_url || payload.url || payload.deploy_ssl_url,
      targetPath: "netlify"
    };
  }
}

module.exports = {
  DeploymentService,
  zipFiles
};
