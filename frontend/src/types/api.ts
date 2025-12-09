// API Types matching backend schemas

export type SessionStatus = "active" | "archived";
export type JobStatus = "pending" | "running" | "completed" | "failed";
export type AgentType =
  | "expander"
  | "critic_ai"
  | "critic_zinsser"
  | "critic_strunk"
  | "planner";
export type ContentType = "notes" | "existing";
export type SourceType = "user" | "expander" | "iteration";
export type Severity = "info" | "suggestion" | "warning" | "error";

// Session types
export interface Session {
  id: string;
  title: string;
  description: string | null;
  status: SessionStatus;
  original_content: string | null;
  content_type: ContentType;
  created_at: string;
  updated_at: string;
}

export interface SessionCreate {
  title: string;
  description?: string | null;
  original_content?: string | null;
  content_type?: ContentType;
}

export interface SessionUpdate {
  title?: string;
  description?: string | null;
  status?: SessionStatus;
}

export interface SessionDetail extends Session {
  drafts: Draft[];
  jobs: AgentJob[];
}

export interface SessionListResponse {
  sessions: Session[];
  total: number;
}

// Draft types
export interface Draft {
  id: string;
  session_id: string;
  version: number;
  content: string;
  is_current: boolean;
  source_type: SourceType;
  source_job_id: string | null;
  created_at: string;
}

export interface DraftCreate {
  content: string;
  source_type?: SourceType;
}

// Agent Job types
export interface AgentJob {
  id: string;
  session_id: string;
  agent_type: AgentType;
  status: JobStatus;
  input_draft_id: string | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  error_message: string | null;
  retry_count: number;
}

export interface AgentJobCreate {
  agent_type: AgentType;
  input_draft_id?: string | null;
}

export interface AgentJobDetail extends AgentJob {
  outputs: AgentOutput[];
}

// Agent Output types
export interface AgentOutput {
  id: string;
  job_id: string;
  output_type: string;
  content: string;
  metadata_json: string | null;
  created_at: string;
}

// Critique types
export interface CritiqueItem {
  category: string;
  severity: Severity;
  original_text: string | null;
  suggestion: string;
  explanation: string;
}

export interface CritiqueResult {
  overall_score: number;
  summary: string;
  items: CritiqueItem[];
  strengths: string[];
}

// Expanded text result
export interface ExpandedTextResult {
  expanded_text: string;
  word_count: number;
  sections: string[];
}

// Iteration result
export interface IterationResult {
  revised_text: string;
  changes_made: string[];
  feedback_addressed: string[];
}

// Workflow types
export interface ExpandRequest {
  session_id: string;
  style_guidance?: string | null;
}

export interface CritiqueRequest {
  session_id: string;
  draft_id?: string | null;
  agent_types?: AgentType[];
}

export interface IterateRequest {
  session_id: string;
  draft_id: string;
  selected_feedback: string[];
}

export interface WorkflowResponse {
  job_ids: string[];
  message: string;
}

export interface JobStatusResponse {
  jobs: AgentJob[];
  all_completed: boolean;
  has_errors: boolean;
}

// Health check
export interface HealthResponse {
  status: string;
  version: string;
  environment: string;
}
