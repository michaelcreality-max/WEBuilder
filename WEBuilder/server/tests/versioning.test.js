const { describe, it, expect } = require("vitest");
const { nextVersionLabel, buildUnifiedDiff } = require("../src/services/versioningService");

describe("versioningService", () => {
  it("increments version labels", () => {
    expect(nextVersionLabel()).toBe("V1.0");
    expect(nextVersionLabel("V1.0")).toBe("V1.1");
    expect(nextVersionLabel("V1.9")).toBe("V1.10");
  });

  it("builds unified diffs", () => {
    const diff = buildUnifiedDiff({ "index.html": "<h1>Old</h1>" }, { "index.html": "<h1>New</h1>" });
    expect(diff).toContain("--- index.html");
    expect(diff).toContain("+<h1>New</h1>");
  });
});

