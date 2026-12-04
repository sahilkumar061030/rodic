import type {
  FeedbackRow,
  LoginResponse,
  Me,
  Metrics,
  ProjectDocument,
  Turn,
} from "./types";

const BASE = import.meta.env.VITE_API_BASE ?? "/api";
const TOKEN_KEY = "rodic.token";

export class ApiError extends Error {
  code: string;
  status: number;
  details: unknown;

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;
  try {
    response = await fetch(`${BASE}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(0, "network_error", "Cannot reach the API. Is it running?");
  }

  if (response.status === 204) return undefined as T;

  const text = await response.text();
  const payload = text ? safeJson(text) : null;

  if (!response.ok) {
    const code = (payload?.code as string) ?? "error";
    const message = (payload?.message as string) ?? `Request failed (${response.status})`;
    throw new ApiError(response.status, code, message, payload?.details);
  }
  return payload as T;
}

function safeJson(text: string): any {
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

export const api = {
  login: (email: string, password: string) =>
    request<LoginResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  me: () => request<Me>("/auth/me"),

  documents: (params: { status?: string; doc_type?: string } = {}) => {
    const query = new URLSearchParams();
    if (params.status) query.set("status", params.status);
    if (params.doc_type) query.set("doc_type", params.doc_type);
    const suffix = query.toString() ? `?${query}` : "";
    return request<ProjectDocument[]>(`/documents${suffix}`);
  },

  document: (id: string) => request<ProjectDocument>(`/documents/${id}`),

  versions: (id: string) => request<any[]>(`/documents/${id}/versions`),

  upload: (form: FormData) =>
    request<ProjectDocument>("/documents", { method: "POST", body: form }),

  replace: (id: string, form: FormData) =>
    request<{ version_id: string; version_no: number; status: string }>(
      `/documents/${id}/replace`,
      { method: "POST", body: form },
    ),

  feedback: (messageId: string, rating: "up" | "down", comment?: string) =>
    request<{ id: string }>("/feedback", {
      method: "POST",
      body: JSON.stringify({ message_id: messageId, rating, comment }),
    }),

  adminFeedback: (params: { rating?: string; since?: string } = {}) => {
    const query = new URLSearchParams();
    if (params.rating) query.set("rating", params.rating);
    if (params.since) query.set("since", params.since);
    const suffix = query.toString() ? `?${query}` : "";
    return request<FeedbackRow[]>(`/admin/feedback${suffix}`);
  },

  metrics: () => request<Metrics>("/admin/metrics"),

  variants: () => request<{ active: string; variants: any[] }>("/admin/variants"),

  meta: () => request<any>("/admin/meta"),
};

export function pdfUrl(documentId: string, versionId?: string | null): string {
  const token = getToken() ?? "";
  const version = versionId ? `?version_id=${versionId}` : "";
  // pdf.js fetches with the token as a query parameter because a <Document file>
  // cannot set headers. The endpoint is still access-checked server side.
  return `${BASE}/documents/${documentId}/file${version}${
    version ? "&" : "?"
  }token=${encodeURIComponent(token)}`;
}

export type { Turn };
