export type Role = "admin" | "engineer" | "head_office";

export interface Me {
  id: string;
  email: string;
  name: string;
  role: Role;
  packages: string[];
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: Me;
}

export interface BBox {
  page: number;
  rotate: number;
  w: number;
  h: number;
  rects: number[][];
}

export interface Citation {
  chunk_id: string;
  document_id: string;
  title: string;
  page: number;
  clause_no: string | null;
  excerpt: string;
  bbox?: BBox | null;
}

export interface Statement {
  index: number;
  text: string;
  citations: Citation[];
}

export interface Passage {
  chunk_id: string;
  document_id: string;
  title: string;
  page: number;
  page_end: number;
  clause_no: string | null;
  excerpt: string;
  chunk_type: string;
  bbox?: BBox | null;
  score?: number | null;
}

export interface Amendment {
  target_clause_no: string;
  change_type: string;
  circular_title: string;
  circular_document_id: string;
  circular_page: number;
  effective_date: string;
  old_text: string;
  new_text: string;
  summary: string;
}

export interface DoneInfo {
  latency_ms: number;
  tokens_in: number;
  tokens_out: number;
  cost_usd: number;
  dropped_statements: number;
  not_found: boolean;
  degraded: boolean;
}

export interface Turn {
  id: string;
  question: string;
  conversationId?: string;
  messageId?: string;
  statements: Statement[];
  amendments: Amendment[];
  closest: Passage[];
  notFoundMessage?: string;
  notFound: boolean;
  done?: DoneInfo;
  error?: string;
  streaming: boolean;
  asOn?: string;
}

export interface DocVersion {
  id: string;
  version_no: number;
  is_active: boolean;
  status: "queued" | "processing" | "ready" | "failed";
  failure_reason: string | null;
  sha256: string;
  page_count: number;
  chunk_count: number;
  uploaded_at: string;
  indexed_at: string | null;
}

export interface ProjectDocument {
  id: string;
  title: string;
  doc_type: string;
  authority: number;
  issue_date: string;
  effective_date: string;
  package_scope: string | null;
  package_code: string | null;
  status: "queued" | "processing" | "ready" | "failed";
  status_reason: string | null;
  current_version_id: string | null;
  current_version: DocVersion | null;
  created_at: string;
}

export interface FeedbackRow {
  id: string;
  message_id: string;
  user_email: string;
  user_name: string;
  rating: "up" | "down";
  comment: string | null;
  answer_preview: string;
  created_at: string;
}

export interface Metrics {
  answers: number;
  avg_latency_ms: number;
  total_cost_usd: number;
  dropped_statements: number;
  not_found_rate: number;
  degraded_answers: number;
  feedback: { up: number; down: number };
  documents_by_status: Record<string, number>;
}
