const { createPatch } = require("diff");

function nextVersionLabel(currentVersion) {
  if (!currentVersion) {
    return "V1.0";
  }
  const match = /^V(\d+)\.(\d+)$/.exec(currentVersion);
  if (!match) {
    return "V1.0";
  }
  const major = Number(match[1]);
  const minor = Number(match[2]) + 1;
  return `V${major}.${minor}`;
}

function buildUnifiedDiff(previousFiles = {}, nextFiles = {}) {
  const filenames = [...new Set([...Object.keys(previousFiles), ...Object.keys(nextFiles)])].sort();
  return filenames
    .map((filename) =>
      createPatch(
        filename,
        previousFiles[filename] || "",
        nextFiles[filename] || "",
        "previous",
        "next"
      )
    )
    .join("\n");
}

module.exports = {
  nextVersionLabel,
  buildUnifiedDiff
};

