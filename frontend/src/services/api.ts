// API client service

import type {
  AgentJobCreate,
  AgentJobDetail,
  AgentJobResponse,
  AgentOutput,
  CritiqueRequest,
  Draft,
  DraftCreate,
  ExpandRequest,
  HealthResponse,
  IterateRequest,
  JobStatusResponse,
  Session,
  SessionCreate,
  SessionDetail,
  SessionListResponse,
  SessionUpdate,
  WorkflowResponse,
} from "@/types/api";

const API_BASE = "/api/v1";

class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public details?: unknown
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function fetchApi<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const config: RequestInit = {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  };

  const response = await fetch(url, config);

  if (!response.ok) {
    let errorData;
    try {
      errorData = await response.json();
    } catch {
      errorData = { detail: response.statusText };
    }
    throw new ApiError(
      response.status,
      errorData.detail || "API request failed",
      errorData
    );
  }

  // Handle 204 No Content
  if (response.status === 204) {
    return undefined as T;
  }

  return response.json();
}

// Session API
export const sessionsApi = {
  list: (params?: { status?: string; limit?: number; offset?: number }) => {
    const searchParams = new URLSearchParams();
    if (params?.status) searchParams.set("status", params.status);
    if (params?.limit) searchParams.set("limit", params.limit.toString());
    if (params?.offset) searchParams.set("offset", params.offset.toString());
    const query = searchParams.toString();
    return fetchApi<SessionListResponse>(
      `/sessions${query ? `?${query}` : ""}`
    );
  },

  get: (id: string) => fetchApi<SessionDetail>(`/sessions/${id}`),

  create: (data: SessionCreate) =>
    fetchApi<Session>("/sessions", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  update: (id: string, data: SessionUpdate) =>
    fetchApi<Session>(`/sessions/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),

  delete: (id: string) =>
    fetchApi<void>(`/sessions/${id}`, {
      method: "DELETE",
    }),
};

// Drafts API
export const draftsApi = {
  list: (sessionId: string) =>
    fetchApi<Draft[]>(`/sessions/${sessionId}/drafts`),

  get: (sessionId: string, draftId: string) =>
    fetchApi<Draft>(`/sessions/${sessionId}/drafts/${draftId}`),

  getCurrent: (sessionId: string) =>
    fetchApi<Draft>(`/sessions/${sessionId}/drafts/current`),

  create: (sessionId: string, data: DraftCreate) =>
    fetchApi<Draft>(`/sessions/${sessionId}/drafts`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  setCurrent: (sessionId: string, draftId: string) =>
    fetchApi<Draft>(`/sessions/${sessionId}/drafts/${draftId}/set-current`, {
      method: "POST",
    }),
};

// Jobs API
export const jobsApi = {
  list: (
    sessionId: string,
    params?: { status?: string; agent_type?: string }
  ) => {
    const searchParams = new URLSearchParams();
    if (params?.status) searchParams.set("status", params.status);
    if (params?.agent_type) searchParams.set("agent_type", params.agent_type);
    const query = searchParams.toString();
    return fetchApi<AgentJobResponse[]>(
      `/sessions/${sessionId}/jobs${query ? `?${query}` : ""}`
    );
  },

  get: (sessionId: string, jobId: string) =>
    fetchApi<AgentJobDetail>(`/sessions/${sessionId}/jobs/${jobId}`),

  create: (sessionId: string, data: AgentJobCreate) =>
    fetchApi<AgentJobResponse>(`/sessions/${sessionId}/jobs`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  checkStatus: (sessionId: string, jobIds: string[]) => {
    const params = new URLSearchParams();
    jobIds.forEach((id) => params.append("job_ids", id));
    return fetchApi<JobStatusResponse>(
      `/sessions/${sessionId}/jobs/status?${params.toString()}`
    );
  },

  getOutputs: (sessionId: string, jobId: string) =>
    fetchApi<AgentOutput[]>(`/sessions/${sessionId}/jobs/${jobId}/outputs`),
};

// Workflow API
export const workflowApi = {
  expand: (data: ExpandRequest) =>
    fetchApi<WorkflowResponse>("/workflow/expand", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  critique: (data: CritiqueRequest) =>
    fetchApi<WorkflowResponse>("/workflow/critique", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  iterate: (data: IterateRequest) =>
    fetchApi<WorkflowResponse>("/workflow/iterate", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  expandAndCritique: (data: ExpandRequest) =>
    fetchApi<WorkflowResponse>("/workflow/expand-and-critique", {
      method: "POST",
      body: JSON.stringify(data),
    }),
};

// Health API
export const healthApi = {
  check: () => fetchApi<HealthResponse>("/health"),
};

export { ApiError };
