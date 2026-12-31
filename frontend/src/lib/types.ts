export type WorkspaceView =
  | 'assessments' | 'requests' | 'attack-surface' | 'identities' | 'matrix' | 'test-suites'
  | 'candidates' | 'findings' | 'evidence' | 'retests' | 'attack-chains' | 'reports';

export type EngagementStatus = 'draft' | 'active' | 'reporting' | 'complete' | 'archived';

export interface Engagement {
  id: string;
  name: string;
  description: string;
  status: EngagementStatus;
  created_at: string;
  updated_at: string;
}

export interface EngagementDetail extends Engagement {
  scope_count: number;
  request_count: number;
}

export interface ScopeRule {
  id: string;
  engagement_id: string;
  scheme: string;
  hostname: string;
  port: number;
  path_prefix: string;
  active: boolean;
}

export interface HeaderEntry {
  name: string;
  value: string;
}

export interface Exchange {
  id: string;
  engagement_id: string;
  parent_exchange_id: string | null;
  identity_id: string | null;
  import_batch_id: string | null;
  endpoint_id: string | null;
  assessment_run_id: string | null;
  discovered_from_exchange_id: string | null;
  crawl_depth: number | null;
  discovery_kind: string | null;
  crawl_error: string | null;
  source_entry_index: number | null;
  auth_source: 'original' | 'identity';
  operator_modified: boolean;
  source: 'raw_import' | 'har' | 'curl' | 'openapi' | 'manual' | 'replay' | 'crawler';
  method: string;
  url: string;
  host: string;
  path: string;
  query: string;
  request_headers: HeaderEntry[];
  request_body: string | null;
  response_status: number | null;
  response_headers: HeaderEntry[];
  response_body: string | null;
  response_elapsed_ms: number | null;
  response_truncated: boolean;
  redirect_chain: string[];
  created_at: string;
}

export interface ExchangeDetail extends Exchange {
  raw_request: string;
}

export interface ExchangeList {
  items: ExchangeSummary[];
  total: number;
}

export type CandidateSummary = Omit<Candidate, 'original' | 'supporting_replays' | 'comparison_result'>;
export type EvidenceSummary = Omit<Evidence, 'snapshot' | 'notes'>;

export type ExchangeSummary = Omit<Exchange,
  'request_headers' | 'request_body' | 'response_headers' | 'response_body' | 'redirect_chain' | 'crawl_error'>;

export type ImportFormat = 'raw' | 'har' | 'curl' | 'openapi';

export interface ImportRequestPreview {
  source_entry_index: number | null;
  method: string;
  url: string;
  header_count: number;
  cookie_count: number;
  body_kind: string | null;
  body_bytes: number;
  response_status: number | null;
  scope_allowed: boolean;
}

export interface ImportEndpointPreview {
  method: string;
  path_template: string;
  server_url: string | null;
  operation_id: string | null;
  auth: string[];
}

export interface ImportPreview {
  import_format: 'har' | 'curl' | 'openapi';
  total_records: number;
  accepted_count: number;
  response_count: number;
  skipped_count: number;
  warnings: string[];
  requests: ImportRequestPreview[];
  endpoints: ImportEndpointPreview[];
}

export interface ImportBatch {
  id: string;
  engagement_id: string;
  display_id: string;
  import_format: 'har' | 'curl' | 'openapi';
  original_filename: string | null;
  status: string;
  total_records: number;
  imported_count: number;
  response_count: number;
  skipped_count: number;
  warning_count: number;
  new_endpoint_count: number;
  known_endpoint_count: number;
  warnings: string[];
  created_at: string;
}

export interface ImportResult {
  batch: ImportBatch;
  request_ids: string[];
  endpoint_ids: string[];
}

export interface AttackSurfaceEndpoint {
  id: string;
  method: string;
  scheme: string | null;
  host: string | null;
  port: number | null;
  path_template: string;
  sources: string[];
  observed_request_count: number;
  declared_by_openapi: boolean;
  state: 'observed_only' | 'declared_only' | 'observed_and_declared' | 'discovered_only';
  metadata: {
    operation_id?: string | null;
    summary?: string | null;
    tags?: string[];
    parameters?: { name?: string; in?: string; required?: boolean }[];
    request_content_types?: string[];
    responses?: Record<string, { content_types?: string[] }>;
    security?: { name?: string; kind?: string; location?: string | null }[];
    crawler_discovery?: { assessment_runs?: string[]; kinds?: string[] };
  };
  created_at: string;
  updated_at: string;
}

export interface Identity {
  id: string;
  engagement_id: string;
  name: string;
  description: string;
  is_anonymous: boolean;
  bearer_token: string | null;
  api_key_header: string | null;
  api_key_value: string | null;
  cookies: HeaderEntry[];
  custom_headers: HeaderEntry[];
  created_at: string;
  updated_at: string;
}

export interface JsonFieldChange {
  path: string;
  a: unknown;
  b: unknown;
}

export interface ResponseDiff {
  status: { a: number | null; b: number | null; changed: boolean };
  content_type: { a: string | null; b: string | null; changed: boolean };
  body_size: { a: number; b: number; delta: number };
  normalized_similarity: number;
  json: {
    present_a: boolean;
    present_b: boolean;
    added_fields: string[];
    removed_fields: string[];
    changed_fields: JsonFieldChange[];
    structural_similarity: number;
  };
  redirects: { a: string[]; b: string[]; changed: boolean };
  header_differences: { name: string; a: string | null; b: string | null }[];
}

export interface Candidate {
  id: string;
  engagement_id: string;
  comparison_id: string | null;
  original_exchange_id: string;
  assessment_run_id: string | null;
  endpoint_id: string | null;
  check_id: string | null;
  suggested_severity: Severity | null;
  affected_exchange_ids: string[];
  supporting_replay_ids: string[];
  title: string;
  category: string;
  confidence: string;
  status: 'candidate' | 'reviewed' | 'promoted' | 'confirmed' | 'rejected';
  review_decision: 'Confirmed' | 'False Positive' | 'Informational' | 'Accepted' | null;
  reviewed_at: string | null;
  archived_at: string | null;
  finding_id: string | null;
  reasoning: string[];
  notes: string;
  target: { method: string; host: string; path: string };
  original: Exchange | null;
  supporting_replays: Exchange[];
  comparison_result: Record<string, unknown>;
  identities: { id: string; name: string }[];
  response_statuses: { exchange_id: string; identity_id: string | null; status: number | null }[];
  operator_notes: OperatorNote[];
  created_at: string;
  updated_at: string;
}

export type AssessmentStatus = 'Pending' | 'Running' | 'Completed' | 'Stopped' | 'Failed';

export interface AssessmentRun {
  id: string;
  engagement_id: string;
  display_id: string;
  target_url: string;
  status: AssessmentStatus;
  max_pages: number;
  max_depth: number;
  max_requests: number;
  requests_per_second: number;
  concurrency: number;
  request_timeout_seconds: number;
  max_response_bytes: number;
  max_query_variants_per_path: number;
  inspect_site_metadata: boolean;
  stop_requested: boolean;
  request_count: number;
  page_count: number;
  resource_count: number;
  endpoint_count: number;
  observation_count: number;
  candidate_count: number;
  failed_request_count: number;
  queued_count: number;
  current_depth: number;
  current_url: string | null;
  warnings: string[];
  stop_reason: string | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  updated_at: string;
}

export interface CrawlDiscovery {
  id: string;
  parent_exchange_id: string | null;
  requested_exchange_id: string | null;
  url: string;
  canonical_url: string;
  depth: number;
  kind: string;
  state: 'discovered' | 'queued' | 'requested' | 'skipped' | 'failed';
  reason: string | null;
}

export interface CrawlForm {
  id: string;
  exchange_id: string;
  action_url: string;
  method: string;
  enctype: string;
  fields: { name: string; type: string; hidden: boolean; has_value: boolean }[];
}

export interface BaselineObservation {
  id: string;
  exchange_id: string | null;
  endpoint_id: string | null;
  candidate_id: string | null;
  check_id: string;
  title: string;
  description: string;
  reason: string;
  confidence: string;
  classification: 'Informational' | 'Candidate';
  suggested_severity: Severity;
  occurrence_count: number;
  affected_exchange_ids: string[];
  details: Record<string, unknown>;
}

export interface AssessmentDetail extends AssessmentRun {
  discoveries: CrawlDiscovery[];
  forms: CrawlForm[];
  observations: BaselineObservation[];
  request_ids: string[];
  candidate_ids: string[];
}

export interface AssessmentCreate {
  target_url: string;
  max_pages: number;
  max_depth: number;
  max_requests: number;
  requests_per_second: number;
  concurrency: number;
  request_timeout_seconds: number;
  max_response_bytes: number;
  max_query_variants_per_path: number;
  inspect_site_metadata: boolean;
}

export interface OperatorNote {
  id: string;
  author_label: string;
  body: string;
  created_at: string;
}

export type Severity = 'Critical' | 'High' | 'Medium' | 'Low' | 'Informational';
export type FindingStatus =
  | 'Open'
  | 'In Remediation'
  | 'Ready for Retest'
  | 'Fixed'
  | 'Accepted Risk'
  | 'Closed';
export type RetestStatus = 'Still Vulnerable' | 'Partially Fixed' | 'Fixed' | 'Unable to Retest';

export interface FindingHistory {
  id: string;
  event_type: string;
  summary: string;
  details: Record<string, unknown>;
  created_at: string;
}

export interface Retest {
  id: string;
  engagement_id: string;
  finding_id: string;
  finding_display_id: string;
  display_id: string;
  status: RetestStatus;
  tested_at: string;
  operator_notes: string;
  evidence_ids: string[];
  created_at: string;
  updated_at: string;
  notes: OperatorNote[];
}

export interface Finding {
  id: string;
  engagement_id: string;
  display_id: string;
  candidate_id: string | null;
  title: string;
  category: string;
  severity: Severity;
  status: FindingStatus;
  affected_asset: string;
  affected_endpoints: string[];
  description: string;
  impact: string;
  reproduction_steps: string[];
  remediation: string;
  references: string[];
  supporting_original_exchange_id: string | null;
  supporting_comparison_id: string | null;
  confirmed_at: string;
  created_at: string;
  updated_at: string;
  archived_at: string | null;
  latest_retest: { display_id: string; status: RetestStatus; tested_at: string } | null;
  evidence_ids: string[];
  notes: OperatorNote[];
  retests: Retest[];
  history: FindingHistory[];
  attack_chains: AttackChainReference[];
}

export interface AttackChainReference {
  id: string;
  display_id: string;
  title: string;
  status: AttackChainStatus;
}

export type EvidenceType =
  | 'HTTP Request/Response'
  | 'Replay'
  | 'Response Comparison'
  | 'Operator Note'
  | 'Text Excerpt';

export interface Evidence {
  id: string;
  engagement_id: string;
  display_id: string;
  evidence_type: EvidenceType;
  title: string;
  snapshot: Record<string, unknown>;
  source_exchange_id: string | null;
  source_comparison_id: string | null;
  source_candidate_id: string | null;
  finding_id: string | null;
  author_label: string;
  captured_at: string;
  notes: OperatorNote[];
}

export type AttackChainStatus = 'Draft' | 'Validated' | 'Archived';
export type AttackChainStepType = 'Finding' | 'Intermediate';

export interface AttackChainEvidence {
  id: string;
  display_id: string;
  title: string;
  evidence_type: EvidenceType;
  captured_at: string;
}

export interface AttackChainFinding {
  id: string;
  display_id: string;
  title: string;
  severity: Severity;
  status: FindingStatus;
}

export interface AttackChainStep {
  id: string;
  position: number;
  step_type: AttackChainStepType;
  finding_id: string | null;
  title: string;
  description: string;
  finding: AttackChainFinding | null;
  evidence: AttackChainEvidence[];
  created_at: string;
  updated_at: string;
}

export interface AttackChainHistory {
  id: string;
  event_type: string;
  summary: string;
  details: Record<string, unknown>;
  created_at: string;
}

export interface AttackChain {
  id: string;
  engagement_id: string;
  display_id: string;
  title: string;
  description: string;
  resulting_impact: string;
  status: AttackChainStatus;
  steps: AttackChainStep[];
  evidence: AttackChainEvidence[];
  finding_count: number;
  severity_composition: Record<string, number>;
  history: AttackChainHistory[];
  created_at: string;
  updated_at: string;
  archived_at: string | null;
}

export interface Comparison {
  id: string;
  engagement_id: string;
  original_exchange_id: string;
  replay_a: Exchange;
  replay_b: Exchange;
  identity_a_id: string;
  identity_b_id: string;
  result: {
    normalized_a: Record<string, unknown>;
    normalized_b: Record<string, unknown>;
    diff: ResponseDiff;
  };
  candidate: Candidate | null;
  created_at: string;
}

export interface AuthorizationMatrixCell {
  state: 'observed' | 'missing_response' | 'not_tested';
  status: number | null;
  evidence_request_id: string | null;
}

export interface AuthorizationMatrix {
  identities: { id: string; name: string; is_anonymous: boolean }[];
  rows: {
    method: string;
    host: string;
    path: string;
    original_request_id: string;
    cells: Record<string, AuthorizationMatrixCell>;
  }[];
}
