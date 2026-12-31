import type { AuthorizationMatrixCell } from './types';

export const MAX_CASES = 200;

export interface CasePolicy {
  original_request_id: string;
  identity_id: string;
  expected: 'allow' | 'deny';
  exact_status: number | null;
  ownership: 'any' | 'own' | 'other' | 'shared';
  content_check: string;
}

export type Review = 'match' | 'mismatch';

export interface CaseResult extends CasePolicy {
  identity_name: string;
  identity_updated_at?: string | null;
  method: string;
  host: string;
  evidence_request_id: string | null;
  status: number | null;
  observed_at: string | null;
  review: Review | null;
  result: 'pass' | 'fail' | 'inconclusive' | 'not_tested';
  reason: string;
}

export interface Summary {
  total: number;
  passed: number;
  failed: number;
  not_tested: number;
  inconclusive: number;
  coverage: number;
}

export interface SuiteSummary {
  id: string;
  name: string;
  version: number;
  archived: boolean;
  case_count: number;
}

export interface RunSummary {
  id: string;
  name: string;
  release_label: string | null;
  version: number;
  created_at: string;
  summary: Summary;
}

export interface RunDetail extends RunSummary {
  cases: CaseResult[];
}

export interface Suite extends SuiteSummary {
  cases: CaseResult[];
  summary: Summary;
  runs: RunSummary[];
}

export const ownershipLabels = {
  any: 'Any resource', own: 'Own resource', other: 'Other owner', shared: 'Shared resource'
};

export const resultLabels = {
  pass: 'Pass', fail: 'Fail', inconclusive: 'Inconclusive', not_tested: 'Not tested'
};

export const reasonLabels: Record<string, string> = {
  status_match: 'Status matched',
  status_mismatch: 'Status differed',
  review_match: 'Content verified',
  review_mismatch: 'Content differed',
  review_required: 'Review required',
  no_observation: 'No saved response',
  request_unavailable: 'Original unavailable',
  identity_unavailable: 'Identity unavailable',
  identity_changed: 'Identity changed since capture',
  modified_request: 'Modified request',
  redirected: 'Redirect followed',
  missing_response: 'Missing response',
  truncated: 'Incomplete response',
  unexpected_status: 'Ambiguous HTTP status'
};

export function casePolicy(item: CasePolicy): CasePolicy {
  const { original_request_id, identity_id, expected, exact_status, ownership, content_check } = item;
  return { original_request_id, identity_id, expected, exact_status, ownership, content_check };
}

export function cellKey(item: Pick<CasePolicy, 'original_request_id' | 'identity_id'>): string {
  return JSON.stringify([item.original_request_id, item.identity_id]);
}

export function displayCell(cell: AuthorizationMatrixCell, result?: CaseResult): AuthorizationMatrixCell {
  if (!result) return cell;
  const { evidence_request_id, status } = result;
  return {
    evidence_request_id, status,
    state: !evidence_request_id ? 'not_tested' : status === null ? 'missing_response' : 'observed'
  };
}

export function updateCases(items: CasePolicy[], index: number, next: CasePolicy | null): CasePolicy[] {
  if (index < 0 && next && items.length >= MAX_CASES) {
    throw new Error(`A suite can contain up to ${MAX_CASES} test cases.`);
  }
  const cases = items.map(casePolicy);
  if (next && cases.some((item, i) => i !== index && cellKey(item) === cellKey(next))) {
    throw new Error('This request and identity already have a test case in this suite.');
  }
  if (index < 0 && next) cases.push(casePolicy(next));
  else if (index >= 0 && next) cases[index] = casePolicy(next);
  else if (index >= 0) cases.splice(index, 1);
  return cases;
}

export function expectationLabel(item: CasePolicy): string {
  const allow = item.expected === 'allow';
  return (allow ? 'Allow' : 'Deny') + ' · ' + (item.exact_status ?? (allow ? '2xx' : '401/403'));
}

export function runPayload(suite: Pick<Suite, 'version' | 'cases'>, reviews: Record<string, Review>, label = '') {
  return {
    ...(label.trim() ? { release_label: label.trim() } : {}),
    version: suite.version,
    evidence_ids: suite.cases.map(item => item.evidence_request_id),
    reviews
  };
}

export function releaseLabelError(label: string) {
  const value = label.trim();
  if (Array.from(value).length > 80) return 'Use up to 80 characters.';
  return /^[\p{L}\p{M}\p{N}._+#/() -]*$/u.test(value)
    ? '' : 'Use letters, numbers, spaces or . _ + # / ( ) -';
}

export function runLabel(run: RunSummary, number: number): string {
  const label = run.release_label ? ` · ${run.release_label}` : '';
  return `#${number}${label} · ${new Date(run.created_at).toLocaleString()} · Suite v${run.version}`;
}

export const changeLabels = {
  regression: 'Regression', still_failing: 'Still failing', recovered: 'Recovered',
  policy_changed: 'Policy changed', identity_changed: 'Identity changed',
  no_new_evidence: 'No new evidence', unresolved: 'Unresolved',
  added: 'Added', removed: 'Removed', still_passing: 'Still passing'
};
export type Change = keyof typeof changeLabels;

export interface CaseComparison {
  baseline: CaseResult | null;
  current: CaseResult | null;
  change: Change;
}

export interface RunComparison {
  baseline: RunSummary;
  current: RunSummary;
  cases: CaseComparison[];
  counts: Record<Change, number>;
  comparable: number;
  coverage_delta_pp: number;
}

export function comparisonPair(runs: RunSummary[], selected?: string): [string, string] | null {
  if (runs.length < 2) return null;
  const position = runs.findIndex(item => item.id === selected);
  const current = Math.max(0, Math.min(position, runs.length - 2));
  return [runs[current + 1].id, runs[current].id];
}

export function comparisonRows(cases: CaseComparison[], filter: Change | '') {
  if (filter) return cases.filter(item => item.change === filter);
  const order = Object.keys(changeLabels);
  return [...cases].sort((a, b) => order.indexOf(a.change) - order.indexOf(b.change));
}
