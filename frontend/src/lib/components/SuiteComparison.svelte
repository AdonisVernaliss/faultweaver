<script lang="ts">
  import Icon from './Icon.svelte';
  import {
    changeLabels, comparisonRows, expectationLabel, ownershipLabels, reasonLabels, resultLabels, runLabel,
    type CaseResult, type Change, type RunComparison, type RunSummary
  } from '../suites';

  let { runs, comparison, paths, busy, onopen, oncompare }: {
    runs: RunSummary[];
    comparison: RunComparison;
    paths: Map<string, string>;
    busy: boolean;
    onopen: (id: string) => void;
    oncompare: (baselineId: string, currentId: string) => void;
  } = $props();

  let filter = $state<Change | ''>('');
  const sides = ['baseline', 'current'] as const;
  const changes = Object.keys(changeLabels) as Change[];
  const rows = $derived(comparisonRows(comparison.cases, filter));
  const baselineIndex = $derived(runs.findIndex(item => item.id === comparison.baseline.id));
  const currentIndex = $derived(runs.findIndex(item => item.id === comparison.current.id));
  const delta = $derived(comparison.coverage_delta_pp);

  function choose(select: HTMLSelectElement, side: typeof sides[number]) {
    const id = select.value;
    select.value = comparison[side].id;
    if (busy) return;
    if (side === 'baseline') oncompare(id, comparison.current.id);
    else oncompare(comparison.baseline.id, id);
  }
</script>

{#snippet observation(item: CaseResult | null, side: string, changedPolicy: boolean)}
  <td>
    <span class="mobile-label">{side}</span>
    {#if item}
      <div class="reading">
        <strong class={item.result}>{resultLabels[item.result]}</strong>
        {#if item.evidence_request_id}
          <button type="button" class="source" onclick={() => onopen(item.evidence_request_id!)}
            aria-label={`Open ${side} observation for ${item.identity_name} · ${item.original_request_id.slice(0, 8)}`}>
            HTTP {item.status ?? '—'} <Icon name="open" size={14} />
          </button>
        {/if}
      </div>
      <small>{reasonLabels[item.reason] ?? item.reason}</small>
      {#if changedPolicy}
        <small>{expectationLabel(item)} · {ownershipLabels[item.ownership]}</small>
        {#if item.content_check}<small>{item.content_check}</small>{/if}
      {/if}
      {#if item.observed_at}<time datetime={item.observed_at}>{new Date(item.observed_at).toLocaleString()}</time>{/if}
    {:else}
      <small>Outside this run</small>
    {/if}
  </td>
{/snippet}

<section class="comparison" aria-label="Run comparison" aria-busy={busy}>
  <div class="pair">
    {#each sides as side}
      {@const entry = comparison[side]}
      <div>
        <label class="stack-form">
          <span class="eyebrow">{side === 'baseline' ? 'Baseline run' : 'Current run'}</span>
          <select value={entry.id} aria-disabled={busy} onchange={(event) => choose(event.currentTarget, side)}>
            {#each runs as run, index}
              <option value={run.id} disabled={side === 'baseline' ? index <= currentIndex : index >= baselineIndex}>
                {runLabel(run, runs.length - index)}
              </option>
            {/each}
          </select>
        </label>
        <small>{entry.name} · {entry.summary.total} cases · {entry.summary.coverage}% coverage</small>
      </div>
    {/each}
  </div>

  <div class="comparison-metrics" aria-live="polite">
    <div><strong class:fail={comparison.counts.regression > 0}>{comparison.counts.regression}</strong>Regressions</div>
    <div><strong class:pass={comparison.counts.recovered > 0}>{comparison.counts.recovered}</strong>Recovered</div>
    <div><strong class:inconclusive={comparison.counts.still_failing > 0}>{comparison.counts.still_failing}</strong>Still failing</div>
    <div><strong>{comparison.comparable} / {comparison.cases.length}</strong>Comparable</div>
    <div><strong>{delta > 0 ? '+' : ''}{delta} pp</strong>Coverage change</div>
  </div>

  <div class="ledger-heading">
    <div>
      <h2>Case changes</h2>
      <p>Coverage is calculated separately for each run. Added and removed cases affect the totals.</p>
    </div>
    <label class="stack-form">
      <select aria-label="Filter changes" bind:value={filter}>
        <option value="">All outcomes ({comparison.cases.length})</option>
        {#each changes as change}
          <option value={change}>{changeLabels[change]} ({comparison.counts[change]})</option>
        {/each}
      </select>
    </label>
  </div>
  <table aria-label="Case changes">
    <thead>
      <tr><th>Request / identity</th><th>Baseline</th><th>Current</th><th>Change</th></tr>
    </thead>
    <tbody>
      {#each rows as row}
        {@const item = row.current ?? row.baseline!}
        {@const changedPolicy = row.change === 'policy_changed'}
        <tr>
          <th scope="row">
            <strong>{row.baseline && row.baseline.identity_name !== item.identity_name ? row.baseline.identity_name + ' → ' : ''}{item.identity_name}</strong>
            <code>{item.method} {item.host}{paths.get(item.original_request_id) ?? ''}</code>
            <small>Request {item.original_request_id.slice(0, 8)}</small>
            {#if !changedPolicy}
              <small>{expectationLabel(item)} · {ownershipLabels[item.ownership]}</small>
              {#if item.content_check}<small>{item.content_check}</small>{/if}
            {/if}
          </th>
          {@render observation(row.baseline, 'Baseline', changedPolicy)}
          {@render observation(row.current, 'Current', changedPolicy)}
          <td class="outcome">
            <strong class={row.change}>{changeLabels[row.change]}</strong>
            {#if row.change === 'no_new_evidence'}
              <small>No distinct response captured after the baseline.</small>
            {:else if row.change === 'identity_changed'}
              <small>Identity details changed.</small>
            {/if}
          </td>
        </tr>
      {:else}
        <tr><td class="empty" colspan="4">No cases match this filter.</td></tr>
      {/each}
    </tbody>
  </table>
</section>

<style>
  .comparison { color: var(--text); font-size: var(--body); }
  .pair { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem; }
  .pair > div, .stack-form > * { min-width: 0; }
  .stack-form { gap: 0.5rem; }
  .stack-form select { font-size: var(--body); }
  .stack-form select[aria-disabled="true"] { cursor: progress; opacity: 0.75; }
  .eyebrow { color: var(--accent-bright); text-transform: uppercase; }
  .comparison-metrics {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    background: var(--border);
    border: 1px solid var(--border);
    gap: 1px;
    margin: 1.2rem 0;
  }
  .comparison-metrics div { padding: 0.9rem; background: var(--panel); color: #a7b3aa; }
  .comparison-metrics strong { display: block; color: var(--text); font: 600 1.15rem var(--mono); margin-bottom: 0.4rem; }
  .ledger-heading, .reading { display: flex; flex-wrap: wrap; gap: 0.55rem; align-items: center; }
  .ledger-heading { justify-content: space-between; margin-bottom: 0.8rem; }
  h2 { margin: 0; font-size: 1.06rem; }
  small, code, time, p { display: block; color: #a4afa7; font-size: var(--control); line-height: 1.45; margin: 0.28rem 0 0; overflow-wrap: anywhere; }
  table { width: 100%; table-layout: fixed; text-align: left; border-collapse: collapse; border: 1px solid var(--border); }
  th, td { padding: 0.85rem 1rem; font-weight: 400; vertical-align: top; overflow-wrap: anywhere; }
  thead th, .mobile-label { color: #a4afa7; font: 600 var(--small) var(--mono); text-transform: uppercase; letter-spacing: 0.05em; }
  thead th:first-child { width: 31%; }
  thead th:last-child { width: 19%; }
  tbody tr { background: var(--panel); border-top: 1px solid var(--border); }
  tbody tr:hover { background: var(--panel-raised); }
  .mobile-label { display: none; }
  .source { background: none; padding: 0.28rem 0; margin: -0.28rem 0; color: var(--accent-bright); border: none; font: var(--body) var(--mono); }
  .source:hover { text-decoration: underline; }
  :is(select, button):focus-visible { outline: 2px solid var(--accent-bright); outline-offset: 2px; }
  .comparison .regression, .comparison .fail { color: #e99992; }
  .comparison .pass, .comparison .recovered, .still_passing { color: var(--accent-bright); }
  .comparison .inconclusive, .still_failing, .policy_changed, .identity_changed { color: #d9b778; }
  .empty { padding: 1.6rem; text-align: center; }
  @media (max-width: 1040px) {
    .comparison-metrics { grid-template-columns: repeat(6, minmax(0, 1fr)); }
    .comparison-metrics div { grid-column: span 2; }
    .comparison-metrics div:nth-last-child(-n+2) { grid-column: span 3; }
    th, td { padding: 0.7rem; }
  }
  @media (max-width: 820px) {
    .pair { grid-template-columns: minmax(0, 1fr); }
    .ledger-heading label { width: 100%; }
    .comparison-metrics div { font-size: var(--control); padding: 0.7rem 0.5rem; }
    .comparison-metrics strong { font-size: 0.98rem; }
    table, tbody { display: block; }
    thead { position: absolute; width: 1px; height: 1px; clip-path: inset(50%); overflow: hidden; }
    tbody tr { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); }
    tbody th, .outcome, .empty { grid-column: 1 / -1; }
    tbody td { border-top: 1px solid var(--border-soft); }
    .mobile-label { display: block; margin-bottom: 0.65rem; }
    .source { min-height: 2rem; }
  }
</style>
