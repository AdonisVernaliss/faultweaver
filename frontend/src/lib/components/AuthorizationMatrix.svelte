<script lang="ts">
  import Icon from './Icon.svelte';
  import { cellKey, displayCell, expectationLabel, resultLabels, type CaseResult } from '../suites';
  import type { AuthorizationMatrix as Matrix } from '../types';

  let { matrix, cases, editable, onopen, onedit }: {
    matrix: Matrix;
    cases: CaseResult[];
    editable: boolean;
    onopen: (id: string) => void;
    onedit: (original: string, identity: string, index: number) => void;
  } = $props();

  const byCell = $derived(new Map(cases.map((item, index) => [cellKey(item), index])));
  let available = $state(0);
  // Switch to labelled groups when one column per identity would overflow.
  const grouped = $derived(available < Math.max(560, 280 + 155 * matrix.identities.length));
</script>

<div class="matrix-scroll">
  <!-- Measure width independently of the table height, which changes when rows regroup. -->
  <div aria-hidden="true" bind:clientWidth={available}></div>
  <table class="auth-matrix" class:grouped aria-label="Authorization matrix">
    <thead class:sr-only={grouped}>
      <tr>
        <th scope="col">Request</th>
        {#each matrix.identities as identity}<th scope="col">{identity.name}</th>{/each}
      </tr>
    </thead>
    <tbody>
      {#each matrix.rows as row}
        <tr>
          <th scope="row">
            <div class="request">
              <span class="method-badge">{row.method}</span>
              <div><code>{row.path}</code><small>{row.host} · {row.original_request_id.slice(0, 8)}</small></div>
            </div>
          </th>
          {#each matrix.identities as identity}
            {@const index = byCell.get(cellKey({ original_request_id: row.original_request_id, identity_id: identity.id })) ?? -1}
            {@const item = cases[index]}
            {@const cell = displayCell(row.cells[identity.id], item)}
            <td class:observed={cell.state === 'observed'} class:missing={cell.state === 'missing_response'} class:failed={item?.result === 'fail'} class:pending={item?.result === 'inconclusive'}>
              {#if grouped}<span class="identity" aria-hidden="true">{identity.name}</span>{/if}
              {#if cell.evidence_request_id}
                <button class="observation" type="button" onclick={() => onopen(cell.evidence_request_id!)}
                  aria-label={`Open ${identity.name} response ${cell.status ?? cell.state} · ${row.method} ${row.path}`}>
                  <strong>{cell.status ?? '—'}</strong><small>{cell.state.replace('_', ' ')}</small>
                </button>
              {:else}
                <span><strong>—</strong><small>not tested</small></span>
              {/if}
              {#if item || editable}
                <button class="policy" type="button" disabled={!editable}
                  aria-label={`${item ? 'Edit' : 'Set'} expectation for ${identity.name} · ${row.method} ${row.path}`}
                  onclick={() => onedit(row.original_request_id, identity.id, index)}>
                  {#if item}
                    {expectationLabel(item)}
                    <b>{resultLabels[item.result]}</b>
                  {:else}
                    <Icon name="plus" /> Expectation
                  {/if}
                </button>
              {/if}
            </td>
          {/each}
        </tr>
      {:else}
        <tr><td colspan={matrix.identities.length + 1} class="matrix-empty">Import requests to establish matrix rows.</td></tr>
      {/each}
    </tbody>
  </table>
</div>

<style>
  .request { display: grid; grid-template-columns: auto minmax(0, 1fr); align-items: center; gap: 0.6rem; }
  .auth-matrix th, .auth-matrix td { overflow-wrap: anywhere; }
  .grouped, .grouped tbody { display: block; }
  .grouped tbody tr {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 13rem), 1fr));
    border-top: 1px solid var(--border);
  }
  .grouped tbody th, .grouped .matrix-empty { grid-column: 1 / -1; }
  .grouped tbody th { background: var(--bg); }
  .grouped tbody th code, .grouped tbody th small { white-space: normal; }
  .grouped td .identity { color: var(--text); font-weight: 600; margin-bottom: 0.35rem; }
  .auth-matrix td button { min-height: 32px; }
  .grouped td button { min-height: 40px; }
  .auth-matrix td { vertical-align: top; }
  .auth-matrix td .policy {
    margin-top: 0.55rem;
    color: var(--accent-bright);
    font-size: var(--control);
    line-height: 1.4;
  }
  .policy:hover, .observation:hover strong { text-decoration: underline; }
  .policy b { display: block; }
  .auth-matrix td.failed { background: #271a18; }
  .auth-matrix td.failed strong, .failed b { color: var(--danger); }
  .auth-matrix td.pending { background: #211e16; }
  .auth-matrix td.pending strong, .pending b { color: var(--warning); }
</style>
