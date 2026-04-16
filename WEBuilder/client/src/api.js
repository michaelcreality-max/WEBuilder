const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

export function getToken() {
  return localStorage.getItem("webuilder_token") || "";
}

export function setToken(token) {
  localStorage.setItem("webuilder_token", token);
}

export function clearToken() {
  localStorage.removeItem("webuilder_token");
}

async function apiFetch(path, options = {}) {
  const headers = new Headers(options.headers || {});
  const token = getToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.error || `Request failed with ${response.status}`);
  }
  return response.json();
}

export const api = {
  authUrl: `${API_BASE_URL}/api/auth/google`,
  getMe: () => apiFetch("/api/auth/me"),
  logout: () => apiFetch("/api/auth/logout", { method: "POST" }),
  listProjects: () => apiFetch("/api/projects"),
  createProject: (payload) => apiFetch("/api/projects", { method: "POST", body: JSON.stringify(payload) }),
  getProject: (projectId) => apiFetch(`/api/projects/${projectId}`),
  startGeneration: (projectId, payload) =>
    apiFetch(`/api/projects/${projectId}/generate`, { method: "POST", body: JSON.stringify(payload) }),
  deployProject: (projectId, payload) =>
    apiFetch(`/api/projects/${projectId}/deploy`, { method: "POST", body: JSON.stringify(payload) }),
  getGenerationFiles: (projectId, generationId) => apiFetch(`/api/projects/${projectId}/generations/${generationId}/files`),
  getReleaseFiles: (projectId, releaseId) => apiFetch(`/api/projects/${projectId}/releases/${releaseId}/files`),
  rollbackRelease: (projectId, releaseId, payload) =>
    apiFetch(`/api/projects/${projectId}/releases/${releaseId}/rollback`, {
      method: "POST",
      body: JSON.stringify(payload || {})
    }),
  listAdminProjects: () => apiFetch("/api/admin/projects"),
  getAdminVersions: (projectId) => apiFetch(`/api/admin/projects/${projectId}/versions`),
  publishAdminProject: (projectId, payload) =>
    apiFetch(`/api/admin/projects/${projectId}/deploy`, { method: "POST", body: JSON.stringify(payload) }),
  rollbackAdminRelease: (projectId, releaseId, payload) =>
    apiFetch(`/api/admin/projects/${projectId}/releases/${releaseId}/rollback`, {
      method: "POST",
      body: JSON.stringify(payload || {})
    }),
  startAdminGeneration: (projectId, payload) =>
    apiFetch(`/api/admin/projects/${projectId}/generate`, { method: "POST", body: JSON.stringify(payload) })
};

export function wsUrl() {
  const token = getToken();
  const base = import.meta.env.VITE_WS_BASE_URL || `${location.protocol === "https:" ? "wss" : "ws"}://${location.host}`;
  return `${base}/ws?token=${encodeURIComponent(token)}`;
}

