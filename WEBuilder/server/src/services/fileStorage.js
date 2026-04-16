const fs = require("fs/promises");
const path = require("path");
const config = require("../config");

function resolveProjectRoot(ownerId, projectId) {
  return path.join(config.storageRoot, ownerId, projectId);
}

async function ensureDir(dirPath) {
  await fs.mkdir(dirPath, { recursive: true });
  return dirPath;
}

async function writeFiles(dirPath, files) {
  await ensureDir(dirPath);
  for (const [filename, content] of Object.entries(files)) {
    await fs.writeFile(path.join(dirPath, filename), content, "utf8");
  }
}

async function writeSnapshot({ ownerId, projectId, bucket, snapshotId, files }) {
  const baseDir = resolveProjectRoot(ownerId, projectId);
  const snapshotDir = path.join(baseDir, bucket, snapshotId);
  await writeFiles(snapshotDir, files);
  return snapshotDir;
}

async function readSnapshot(snapshotPath) {
  const entries = await fs.readdir(snapshotPath);
  const files = {};
  for (const entry of entries) {
    const filePath = path.join(snapshotPath, entry);
    const stats = await fs.stat(filePath);
    if (stats.isFile()) {
      files[entry] = await fs.readFile(filePath, "utf8");
    }
  }
  return files;
}

async function copySnapshot(sourcePath, destinationPath) {
  const files = await readSnapshot(sourcePath);
  await writeFiles(destinationPath, files);
  return files;
}

module.exports = {
  ensureDir,
  writeSnapshot,
  readSnapshot,
  copySnapshot
};

