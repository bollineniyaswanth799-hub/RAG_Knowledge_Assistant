const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";
const CLIENT_SESSION_KEY = "rag-knowledge-assistant-client";

export function getClientSession() {
  let clientSession = sessionStorage.getItem(CLIENT_SESSION_KEY);
  if (!clientSession) {
    clientSession = crypto.randomUUID();
    sessionStorage.setItem(CLIENT_SESSION_KEY, clientSession);
  }
  return clientSession;
}

async function request(path, { clientSession, ...options } = {}) {
  const headers = new Headers(options.headers || {});
  if (clientSession) {
    headers.set("X-Client-Session", clientSession);
  }
  if (options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });
  } catch {
    throw new Error(
      "The RAG backend could not be reached. Start the FastAPI server and try again.",
    );
  }

  if (!response.ok) {
    let detail =
      response.status === 501
        ? "The API server does not implement this endpoint (HTTP 501). Start the FastAPI backend with `python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload`; a static HTTP server cannot handle chat requests."
        : `Request failed (${response.status}${response.statusText ? ` ${response.statusText}` : ""}).`;
    try {
      const payload = await response.json();
      if (typeof payload.detail === "string") {
        detail = payload.detail;
      }
    } catch {
      // Keep the HTTP status message when the server does not return JSON.
    }
    throw new Error(detail);
  }

  if (response.status === 204) {
    return null;
  }
  return response.json();
}

export const api = {
  getHealth: () => request("/health"),
  getStatus: () => request("/status"),
  getStats: () => request("/stats"),
  getSources: (clientSession) =>
    request("/sources", { clientSession }),
  uploadFiles: (files, clientSession) => {
    const body = new FormData();
    files.forEach((file) => body.append("files", file));
    return request("/documents/upload", {
      method: "POST",
      body,
      clientSession,
    });
  },
  indexUploads: (uploadIds, clientSession) =>
    request("/sources/index", {
      method: "POST",
      body: JSON.stringify({ upload_ids: uploadIds }),
      clientSession,
    }),
  indexUrls: (urls, crawlSameHost, maxPages) =>
    request("/sources/url", {
      method: "POST",
      body: JSON.stringify({
        urls,
        crawl_same_host: crawlSameHost,
        max_pages: maxPages,
      }),
    }),
  removeSource: (sourceId) =>
    request(`/sources/${encodeURIComponent(sourceId)}`, {
      method: "DELETE",
    }),
  chat: (
    question,
    conversationId,
    sourceIds,
    projectId = null,
    regenerate = false,
    webSearch = false,
  ) =>
    request("/chat", {
      method: "POST",
      body: JSON.stringify({
        question,
        conversation_id: conversationId,
        source_ids: sourceIds.length ? sourceIds : null,
        project_id: projectId,
        regenerate,
        web_search: webSearch,
      }),
    }),
  getConversations: ({ includeArchived = false, projectId = null } = {}) => {
    const params = new URLSearchParams({ limit: "500" });
    if (includeArchived) params.set("include_archived", "true");
    if (projectId) params.set("project_id", projectId);
    return request(`/conversations?${params.toString()}`);
  },
  getConversation: (conversationId) =>
    request(`/conversations/${encodeURIComponent(conversationId)}`),
  updateConversation: (conversationId, update) =>
    request(`/conversations/${encodeURIComponent(conversationId)}`, {
      method: "PATCH",
      body: JSON.stringify(update),
    }),
  deleteConversation: (conversationId) =>
    request(`/conversations/${encodeURIComponent(conversationId)}`, {
      method: "DELETE",
    }),
  deleteAllConversations: () =>
    request("/conversations", { method: "DELETE" }),
  getProjects: () => request("/projects"),
  createProject: (name) =>
    request("/projects", { method: "POST", body: JSON.stringify({ name }) }),
  renameProject: (projectId, name) =>
    request(`/projects/${encodeURIComponent(projectId)}`, {
      method: "PATCH",
      body: JSON.stringify({ name }),
    }),
  deleteProject: (projectId) =>
    request(`/projects/${encodeURIComponent(projectId)}`, { method: "DELETE" }),
  getProject: (projectId) =>
    request(`/projects/${encodeURIComponent(projectId)}`),
  addProjectSource: (projectId, documentId) =>
    request(
      `/projects/${encodeURIComponent(projectId)}/sources/${encodeURIComponent(documentId)}`,
      { method: "POST" },
    ),
  removeProjectSource: (projectId, documentId) =>
    request(
      `/projects/${encodeURIComponent(projectId)}/sources/${encodeURIComponent(documentId)}`,
      { method: "DELETE" },
    ),
  getImageStatus: () => request("/images/status"),
};
