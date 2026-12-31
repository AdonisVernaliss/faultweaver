import { describe, expect, it } from 'vitest';
import { comparisonPair, comparisonRows, releaseLabelError, runLabel, runPayload, type RunSummary } from './suites';

const recent: RunSummary = {
  id: 'new', release_label: '1.20', created_at: '2026-10-02T12:00:00Z', name: 'Billing', version: 3,
  summary: { total: 3, passed: 1, failed: 1, inconclusive: 1, not_tested: 0, coverage: 66.67 }
};
const runs = [recent, { ...recent, id: 'middle' }, { ...recent, id: 'first', release_label: null }];

describe('test run comparisons', () => {
  it('keeps release labels distinct from suite revisions and allows unlabeled runs', () => {
    expect(runPayload({ version: 3, cases: [] }, {}, '  1.20 ')).toEqual({
      version: 3, evidence_ids: [], reviews: {}, release_label: '1.20'
    });
    expect(runPayload({ version: 3, cases: [] }, {}, '   ')).not.toHaveProperty('release_label');
    expect(runLabel(recent, 3)).toContain('#3 · 1.20');
    expect(runLabel(runs[2], 1)).toContain('#1');
    expect(runLabel(runs[2], 1)).not.toContain('null');
    expect(releaseLabelError('Сборка #7 (rc-1)')).toBe('');
    expect(releaseLabelError('QA?secret=value')).toBeTruthy();
    expect(releaseLabelError('x'.repeat(81))).toBeTruthy();
  });

  it('counts the same 80 Unicode code points as the release label API', () => {
    const letter = '\u{20000}';
    expect(releaseLabelError(letter.repeat(80))).toBe('');
    expect(releaseLabelError(letter.repeat(81))).toBeTruthy();
  });

  it('pairs a selected run with its predecessor and keeps the oldest selection as baseline', () => {
    expect(comparisonPair(runs)).toEqual(['middle', 'new']);
    expect(comparisonPair(runs, 'middle')).toEqual(['first', 'middle']);
    expect(comparisonPair(runs, 'first')).toEqual(['first', 'middle']);
    expect(comparisonPair([recent])).toBeNull();
    expect(comparisonPair([])).toBeNull();
  });

  it('prioritizes regressions and filters changes without rearranging the saved data', () => {
    const rows = ['removed', 'recovered', 'regression', 'still_passing', 'still_failing'].map(change => ({
      change, baseline: null, current: null
    })) as Parameters<typeof comparisonRows>[0];
    expect(comparisonRows(rows, '')[0].change).toBe('regression');
    expect(comparisonRows(rows, 'still_failing')).toEqual([rows[4]]);
    expect(rows[0].change).toBe('removed');
  });
});
