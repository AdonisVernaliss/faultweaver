import { render } from 'svelte/server';
import { describe, expect, it } from 'vitest';
import Sidebar from './components/Sidebar.svelte';

describe('workspace navigation', () => {
  it.each([
    ['assessments', 'Assessment Runs'], ['requests', 'Requests'], ['attack-surface', 'Attack Surface'],
    ['identities', 'Identities'], ['matrix', 'Auth matrix'], ['test-suites', 'Test suites'],
    ['candidates', 'Candidates'], ['findings', 'Findings'], ['evidence', 'Evidence'],
    ['retests', 'Retests'], ['attack-chains', 'Attack Chains'], ['reports', 'Report']
  ] as const)('identifies %s as the current page for assistive technology', (activeView, name) => {
    const { body } = render(Sidebar, { props: {
      activeView, assessmentCount: 0, requestCount: 0, attackSurfaceCount: 0,
      identityCount: 0, candidateCount: 0, findingCount: 0, evidenceCount: 0, retestCount: 0,
      attackChainCount: 0, onview: () => {}, oncreate: () => {}
    } });
    const current = body.match(/<button\b[^>]*aria-current="page"[^>]*>/g) ?? [];
    expect(current).toHaveLength(1);
    expect(current[0]).toContain(`aria-label="${name}"`);
  });
});
