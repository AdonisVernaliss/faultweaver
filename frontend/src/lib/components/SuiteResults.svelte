<script lang="ts">
  import Icon from './Icon.svelte';
  import {
    expectationLabel, ownershipLabels, reasonLabels, resultLabels, runLabel,
    type CaseResult, type RunDetail, type Suite
  } from '../suites';

  let { suite, run, paths, busy, historyUnavailable, onopen, onedit, onhistory, onremove }: {
    suite: Suite;
    run: RunDetail | null;
    paths: Map<string, string>;
    busy: boolean;
    historyUnavailable: boolean;
    onopen: (id: string) => void;
    onedit: (original: string, identity: string, index: number) => void;
    onhistory: (id: string) => void;
    onremove: (index: number) => void;
  } = $props();

  const report = $derived(run ?? suite);
  const summary = $derived(report.summary);
  const editable = $derived(!suite.archived && !run);
  let filter = $state<CaseResult['result'] | ''>('');
</script>

<div class="bar">
  <div>
    <span class="eyebrow">{run ? 'SAVED RUN' : 'CURRENT PREVIEW'} · SUITE V{report.version}</span>
    <h2>{report.name}{run?.release_label ? ' · ' + run.release_label : ''}</h2>
    <p>{run ? 'Preserved with the policy and observations used for this run.' : 'Preview uses the latest saved response per case. Verify content when recording a run.'}</p>
  </div>
  {#if historyUnavailable}
    <p class="form-note" role="status">Run saved. Use Refresh to reload run history before comparing.</p>
  {:else}
    <label class="history stack-form">
      <span class="eyebrow">RUN HISTORY · {suite.runs.length}</span>
      <select aria-label="Run history" disabled={busy} value={run?.id ?? ''} onchange={(event) => {
        const id = event.currentTarget.value;
        event.currentTarget.value = run?.id ?? '';
        onhistory(id);
      }}>
        <option value="">Current preview</option>
        {#each suite.runs as entry, i}
          <option value={entry.id}>{runLabel(entry, suite.runs.length - i)} · {entry.summary.coverage}%</option>
        {/each}
      </select>
    </label>
  {/if}
</div>
<div class="metrics" aria-label="Suite results">
  <div><strong>{summary.total}</strong>Test cases</div>
  <div class="pass"><strong>{summary.passed}</strong>Passed</div>
  <div class="fail"><strong>{summary.failed}</strong>Failed</div>
  <div class="inconclusive"><strong>{summary.inconclusive}</strong>Inconclusive</div>
  <div><strong>{summary.not_tested}</strong>Not tested</div>
  <div><strong>{summary.coverage}%</strong>Coverage</div>
</div>
<div class="bar sub">
  <p>Coverage counts passes and failures across the {summary.total} declared cases. A failure is a policy mismatch for review.</p>
  <label class="stack-form">
    <select aria-label="Filter test cases" bind:value={filter}>
      <option value="">All results</option>
      {#each Object.entries(resultLabels) as [key, label]}
        <option value={key}>{label}</option>
      {/each}
    </select>
  </label>
</div>
<div class="results">
  <table aria-label="Test cases">
    <thead>
      <tr>
        <th>Request / identity</th>
        <th>Expected</th>
        <th>Observed</th>
        <th>Result</th>
        {#if editable}<th>Actions</th>{/if}
      </tr>
    </thead>
    <tbody>
      {#each report.cases as row, i}
        {#if !filter || row.result === filter}
          <tr>
            <td>
              <strong>{row.identity_name}</strong>
              <code>{row.method} {row.host}{paths.get(row.original_request_id) ?? ''}</code>
              <small>Request · {row.original_request_id.slice(0, 8)}</small>
            </td>
            <td>
              <span class="column-label" aria-hidden="true">Expected</span>
              <strong>{expectationLabel(row)}</strong>
              <small>{ownershipLabels[row.ownership]}</small>
              {#if row.content_check}<small>{row.content_check}</small>{/if}
            </td>
            <td>
              <span class="column-label" aria-hidden="true">Observed</span>
              {#if row.evidence_request_id}
                <button type="button" class="link" onclick={() => onopen(row.evidence_request_id!)}>HTTP {row.status ?? '—'} <Icon name="open" size={14} /></button>
                <small>{row.observed_at ? new Date(row.observed_at).toLocaleString() : ''}</small>
              {:else}
                <span>—</span>
              {/if}
            </td>
            <td class="outcome">
              <strong class={row.result}>{resultLabels[row.result]}</strong>
              <small>{reasonLabels[row.reason] ?? row.reason}</small>
            </td>
            {#if editable}
              <td class="actions">
                <div class="card-actions">
                  <button type="button" class="link" disabled={busy} onclick={() => onedit(row.original_request_id, row.identity_id, i)}>Edit</button>
                  <button type="button" class="link remove" disabled={busy} onclick={() => onremove(i)}>Remove</button>
                </div>
              </td>
            {/if}
          </tr>
        {/if}
      {/each}
      {#if !report.cases.some(row => !filter || row.result === filter)}
        <tr><td colspan={editable ? 5 : 4} class="empty">{summary.total ? 'No cases match this filter.' : 'No cases yet. Add a case here or set an expectation in the authorization matrix.'}</td></tr>
      {/if}
    </tbody>
  </table>
</div>

<style>
  .bar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.8rem; }
  .bar > * { min-width: 0; }
  .history { gap: 0.4rem; max-width: 100%; }
  h2 { margin: 0.25rem 0; font-size: 1.05rem; overflow-wrap: anywhere; }
  p { margin: 0; font-size: var(--body); color: var(--muted); line-height: 1.55; }
  .metrics {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    margin: 1.1rem 0 0.5rem;
    gap: 1px;
    background: var(--border);
    border: 1px solid var(--border);
  }
  .metrics div { padding: 1rem; background: var(--panel); color: var(--muted); font-size: var(--control); }
  .metrics strong { display: block; margin-bottom: 0.45rem; color: var(--text); font: 600 1.2rem var(--mono); }
  .pass strong, .pass, .link { color: var(--accent-bright); }
  .fail strong, .fail, .remove { color: var(--danger); }
  .inconclusive strong, .inconclusive { color: var(--warning); }
  .sub { margin: 0.8rem 0; }
  .results { container-type: inline-size; border: 1px solid var(--border); }
  table { width: 100%; border-collapse: collapse; font-size: var(--body); text-align: left; }
  .column-label { display: none; }
  th { color: var(--muted); text-transform: uppercase; font: 600 var(--small) var(--mono); letter-spacing: 0.06em; }
  td, th { padding: 0.8rem 1rem; }
  td { border-top: 1px solid var(--border); background: var(--panel); overflow-wrap: anywhere; }
  td:first-child:not(.empty) { width: 30%; }
  td:nth-child(2) { width: 24%; }
  small, code { display: block; margin-top: 0.32rem; font-size: var(--control); color: var(--muted); }
  .link { border: none; background: none; padding: 0.25rem 0; font-weight: 600; white-space: nowrap; }
  .link:hover { text-decoration: underline; }
  .empty { text-align: center; color: var(--muted); padding: 2rem; }
  @container (max-width: 48rem) {
    table, tbody { display: block; }
    thead { position: absolute; width: 1px; height: 1px; clip-path: inset(50%); overflow: hidden; }
    tbody tr { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); }
    td { padding: 0.75rem; }
    td:first-child:not(.empty), td:nth-child(2) { width: auto; }
    td:first-child, .outcome, .actions { grid-column: 1 / -1; }
    td:first-child { border-color: var(--border); background: var(--bg); }
    .column-label {
      display: block;
      color: var(--muted);
      font: 600 var(--label) var(--mono);
      text-transform: uppercase;
      margin-bottom: 0.55rem;
    }
    .link { min-height: 36px; }
    .actions { padding-block: 0.2rem; }
    .actions .link { padding-inline: 0.6rem; }
    .outcome { display: flex; gap: 0.5rem; align-items: baseline; flex-wrap: wrap; }
    .outcome small { margin: 0; }
  }
  @media (max-width: 960px) { .metrics { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
  @media (max-width: 560px) {
    .metrics div { padding: 0.7rem 0.45rem; font-size: var(--small); }
    .metrics strong { font-size: 1rem; }
    .history { width: 100%; }
  }
</style>
