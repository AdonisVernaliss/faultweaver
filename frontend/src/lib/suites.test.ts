import { describe, expect, it } from 'vitest';
import { casePolicy, cellKey, displayCell, expectationLabel, runPayload, updateCases, type CaseResult } from './suites';

const observed: CaseResult = {
  original_request_id: 'first', identity_id: 'member', expected: 'allow', exact_status: null,
  ownership: 'own', content_check: 'Only own entries', method: 'GET', host: 'fixture.test',
  identity_name: 'Member', status: 200, observed_at: '2026-10-01T12:00:00Z',
  evidence_request_id: 'proof', reason: 'review_required', result: 'inconclusive', review: null
};

describe('suite definitions', () => {
  it('sends only policy fields back when editing a saved case', () => {
    expect(casePolicy(observed)).toEqual({
      original_request_id: 'first', identity_id: 'member', expected: 'allow', exact_status: null,
      ownership: 'own', content_check: 'Only own entries'
    });
  });

  it('keeps separate requests on the same path distinct and refuses duplicate cells', () => {
    const other = { ...observed, original_request_id: 'second' };
    expect(cellKey(observed)).not.toBe(cellKey(other));
    const cases = updateCases([observed], -1, other);
    expect(cases.map(item => item.original_request_id)).toEqual(['first', 'second']);
    expect(() => updateCases(cases, 0, other)).toThrow(/already/);
    const edited = updateCases(cases, 0, { ...observed, expected: 'deny' });
    expect(edited[0].expected).toBe('deny');
    expect(updateCases(edited, 1, null)).toEqual([edited[0]]);
    expect(observed.expected).toBe('allow');
  });

  it('distinguishes policy defaults from explicit status codes', () => {
    expect(expectationLabel(observed)).toBe('Allow · 2xx');
    expect(expectationLabel({ ...observed, expected: 'deny' })).toBe('Deny · 401/403');
    expect(expectationLabel({ ...observed, expected: 'deny', exact_status: 404 })).toBe('Deny · 404');
  });

  it('shows the response used by the policy when the matrix refreshes at a different time', () => {
    const cell = { state: 'observed', status: 403, evidence_request_id: 'older' } as const;
    expect(displayCell(cell, undefined)).toEqual(cell);
    expect(displayCell(cell, observed)).toEqual({ state: 'observed', status: 200, evidence_request_id: 'proof' });
    expect(displayCell(cell, { ...observed, status: null })).toEqual({
      state: 'missing_response', status: null, evidence_request_id: 'proof'
    });
  });

  it('allows replacing cases at the limit but prevents overflowing the suite', () => {
    const full = Array.from({ length: 200 }, (_, i) => ({ ...observed, original_request_id: String(i) }));
    expect(() => updateCases(full, -1, observed)).toThrow(/200/);
    expect(updateCases(full, 0, observed)).toHaveLength(200);
  });

  it('binds a run to the exact ordered preview and sends no response data', () => {
    const missing = { ...observed, evidence_request_id: null, status: null, reason: 'no_observation' };
    const input = runPayload({ version: 2, cases: [missing, observed] }, { proof: 'match' });
    expect(input).toEqual({ version: 2, evidence_ids: [null, 'proof'], reviews: { proof: 'match' } });
  });
});
