const { randomUUID } = require("crypto");
const { query, withTransaction } = require("../db");

async function createProject({ userId, name, description = "" }) {
  const slug = name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "project";
  const result = await query(
    `
    INSERT INTO projects (id, user_id, name, description, slug)
    VALUES ($1, $2, $3, $4, $5)
    RETURNING *
    `,
    [randomUUID(), userId, name, description, slug]
  );
  return result.rows[0];
}

async function listProjects({ userId, isAdmin = false }) {
  const sql = isAdmin
    ? `
      SELECT p.*, u.email AS owner_email,
             r.version_label AS live_version,
             r.deployed_url AS live_url
      FROM projects p
      JOIN users u ON u.id = p.user_id
      LEFT JOIN LATERAL (
        SELECT version_label, deployed_url
        FROM releases
        WHERE project_id = p.id AND is_live = TRUE
        ORDER BY created_at DESC
        LIMIT 1
      ) r ON TRUE
      ORDER BY p.updated_at DESC NULLS LAST, p.created_at DESC
    `
    : `
      SELECT p.*, NULL::text AS owner_email,
             r.version_label AS live_version,
             r.deployed_url AS live_url
      FROM projects p
      LEFT JOIN LATERAL (
        SELECT version_label, deployed_url
        FROM releases
        WHERE project_id = p.id AND is_live = TRUE
        ORDER BY created_at DESC
        LIMIT 1
      ) r ON TRUE
      WHERE p.user_id = $1
      ORDER BY p.updated_at DESC NULLS LAST, p.created_at DESC
    `;
  const params = isAdmin ? [] : [userId];
  const result = await query(sql, params);
  return result.rows;
}

async function getProject({ projectId, userId, isAdmin = false }) {
  const result = await query(
    `
    SELECT p.*, u.email AS owner_email
    FROM projects p
    JOIN users u ON u.id = p.user_id
    WHERE p.id = $1
      AND ($2::boolean = TRUE OR p.user_id = $3)
    LIMIT 1
    `,
    [projectId, isAdmin, userId]
  );
  return result.rows[0] || null;
}

async function createGeneration({ projectId, userId, prompt, mode }) {
  const id = randomUUID();
  const result = await query(
    `
    INSERT INTO generation_jobs (id, project_id, user_id, prompt, mode, status)
    VALUES ($1, $2, $3, $4, $5, 'queued')
    RETURNING *
    `,
    [id, projectId, userId, prompt, mode]
  );
  await query("UPDATE projects SET updated_at = NOW() WHERE id = $1", [projectId]);
  return result.rows[0];
}

async function markGenerationRunning(generationId) {
  await query("UPDATE generation_jobs SET status = 'running', started_at = NOW() WHERE id = $1", [generationId]);
}

async function markGenerationSucceeded({ generationId, snapshotPath, spec, diagnostics }) {
  const result = await query(
    `
    UPDATE generation_jobs
    SET status = 'succeeded',
        snapshot_path = $2,
        spec_json = $3,
        diagnostics_json = $4,
        completed_at = NOW()
    WHERE id = $1
    RETURNING *
    `,
    [generationId, snapshotPath, JSON.stringify(spec || {}), JSON.stringify(diagnostics || [])]
  );
  return result.rows[0];
}

async function markGenerationFailed({ generationId, errorMessage }) {
  await query(
    `
    UPDATE generation_jobs
    SET status = 'failed',
        error_message = $2,
        completed_at = NOW()
    WHERE id = $1
    `,
    [generationId, errorMessage]
  );
}

async function listProjectHistory(projectId) {
  const generations = await query(
    `
    SELECT id, prompt, mode, status, snapshot_path, spec_json, diagnostics_json, error_message, created_at, started_at, completed_at
    FROM generation_jobs
    WHERE project_id = $1
    ORDER BY created_at DESC
    `,
    [projectId]
  );
  const releases = await query(
    `
    SELECT id, version_label, changelog, diff_text, snapshot_path, deployed_url, is_live, created_at, source_generation_id, created_by
    FROM releases
    WHERE project_id = $1
    ORDER BY created_at DESC
    `,
    [projectId]
  );
  return {
    generations: generations.rows,
    releases: releases.rows
  };
}

async function getGeneration(projectId, generationId) {
  const result = await query(
    `
    SELECT *
    FROM generation_jobs
    WHERE id = $1 AND project_id = $2
    LIMIT 1
    `,
    [generationId, projectId]
  );
  return result.rows[0] || null;
}

async function getRelease(projectId, releaseId) {
  const result = await query(
    `
    SELECT *
    FROM releases
    WHERE id = $1 AND project_id = $2
    LIMIT 1
    `,
    [releaseId, projectId]
  );
  return result.rows[0] || null;
}

async function getLiveRelease(projectId) {
  const result = await query(
    `
    SELECT *
    FROM releases
    WHERE project_id = $1 AND is_live = TRUE
    ORDER BY created_at DESC
    LIMIT 1
    `,
    [projectId]
  );
  return result.rows[0] || null;
}

async function createRelease({
  projectId,
  createdBy,
  versionLabel,
  changelog,
  diffText,
  snapshotPath,
  deployedUrl,
  sourceGenerationId = null,
  restoredFromReleaseId = null
}) {
  return withTransaction(async (client) => {
    await client.query("UPDATE releases SET is_live = FALSE WHERE project_id = $1", [projectId]);
    const result = await client.query(
      `
      INSERT INTO releases (
        id, project_id, created_by, source_generation_id,
        version_label, changelog, diff_text, snapshot_path, deployed_url, is_live, restored_from_release_id
      )
      VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, TRUE, $10)
      RETURNING *
      `,
      [randomUUID(), projectId, createdBy, sourceGenerationId, versionLabel, changelog, diffText, snapshotPath, deployedUrl, restoredFromReleaseId]
    );
    await client.query("UPDATE projects SET updated_at = NOW() WHERE id = $1", [projectId]);
    return result.rows[0];
  });
}

module.exports = {
  createProject,
  listProjects,
  getProject,
  createGeneration,
  markGenerationRunning,
  markGenerationSucceeded,
  markGenerationFailed,
  listProjectHistory,
  getGeneration,
  getRelease,
  getLiveRelease,
  createRelease
};
