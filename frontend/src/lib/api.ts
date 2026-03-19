const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const API_PREFIX = "/api/v1";

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("token");
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_URL}${API_PREFIX}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed: ${res.status}`);
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}

// Auth
export const auth = {
  signup: (data: { email: string; name: string; password: string }) =>
    request<{ access_token: string }>("/auth/signup", { method: "POST", body: JSON.stringify(data) }),
  login: (data: { email: string; password: string }) =>
    request<{ access_token: string }>("/auth/login", { method: "POST", body: JSON.stringify(data) }),
  me: () => request<{ id: string; email: string; name: string }>("/auth/me"),
};

// Workspaces
export const workspaces = {
  list: () => request<Workspace[]>("/workspaces"),
  create: (data: { name: string; slug: string }) =>
    request<Workspace>("/workspaces", { method: "POST", body: JSON.stringify(data) }),
};

// Agents
export const agents = {
  list: (workspaceId: string) =>
    request<Agent[]>(`/workspaces/${workspaceId}/agents`),
  get: (workspaceId: string, agentId: string) =>
    request<Agent>(`/workspaces/${workspaceId}/agents/${agentId}`),
  create: (workspaceId: string, data: AgentCreate) =>
    request<Agent>(`/workspaces/${workspaceId}/agents`, { method: "POST", body: JSON.stringify(data) }),
  update: (workspaceId: string, agentId: string, data: Partial<AgentCreate>) =>
    request<Agent>(`/workspaces/${workspaceId}/agents/${agentId}`, { method: "PATCH", body: JSON.stringify(data) }),
  delete: (workspaceId: string, agentId: string) =>
    request<void>(`/workspaces/${workspaceId}/agents/${agentId}`, { method: "DELETE" }),
};

// Runs
export const runs = {
  list: (workspaceId: string, agentId: string) =>
    request<AgentRun[]>(`/workspaces/${workspaceId}/agents/${agentId}/runs`),
  create: (workspaceId: string, agentId: string, data: { input_text: string }) =>
    request<AgentRun>(`/workspaces/${workspaceId}/agents/${agentId}/runs`, { method: "POST", body: JSON.stringify(data) }),
  get: (workspaceId: string, agentId: string, runId: string) =>
    request<AgentRun>(`/workspaces/${workspaceId}/agents/${agentId}/runs/${runId}`),
};

// Types
export interface Workspace {
  id: string;
  name: string;
  slug: string;
  created_at: string;
}

export interface Agent {
  id: string;
  workspace_id: string;
  name: string;
  description: string | null;
  system_prompt: string;
  model: string;
  temperature: number;
  tools_config: Record<string, unknown> | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface AgentCreate {
  name: string;
  description?: string;
  system_prompt?: string;
  model?: string;
  temperature?: number;
  tools_config?: Record<string, unknown>;
}

export interface AgentRun {
  id: string;
  agent_id: string;
  status: string;
  input_text: string;
  output_text: string | null;
  error: string | null;
  steps: unknown[] | null;
  token_usage: Record<string, number> | null;
  duration_ms: number | null;
  cost_usd: number | null;
  triggered_by: string;
  created_at: string;
  completed_at: string | null;
}
