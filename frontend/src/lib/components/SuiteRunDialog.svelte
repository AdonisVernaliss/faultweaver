<script lang="ts">
  import { api } from '../api';
  import { expectationLabel, ownershipLabels, releaseLabelError, type CaseResult, type Review, type Suite } from '../suites';
  import type { ExchangeDetail } from '../types';
  import DialogShell from './DialogShell.svelte';

  let { suite, engagementId, busy, error, onclose, onrecord }: {
    suite: Suite;
    engagementId: string;
    busy: boolean;
    error: string;
    onclose: () => void;
    onrecord: (reviews: Record<string, Review>, label: string) => void;
  } = $props();

  const checks = $derived(suite.cases.filter(item => item.reason === 'review_required'));
  let index = $state(0);
  const item = $derived(checks[index]);
  let reviews = $state<Record<string, Review>>({});
  let label = $state('');
  const labelError = $derived(releaseLabelError(label));
  const pending = $derived(checks.length - Object.keys(reviews).length);

  async function readResponse(row: CaseResult) {
    const response = await api<ExchangeDetail>(`requests/${row.evidence_request_id}`);
    if (response.engagement_id !== engagementId || response.parent_exchange_id !== row.original_request_id
      || response.identity_id !== row.identity_id || response.id !== row.evidence_request_id) {
      throw new Error('The saved response does not match this test case.');
    }
    return response;
  }

  const response = $derived(item ? readResponse(item) : null);

  function decide(value: string) {
    const id = item.evidence_request_id!;
    if (value === 'match' || value === 'mismatch') reviews[id] = value;
    else delete reviews[id];
  }

  function cancel() {
    if (!busy && ((!label.trim() && !Object.keys(reviews).length) || window.confirm('Discard this unsaved run?'))) onclose();
  }
</script>

<DialogShell eyebrow="OFFLINE EVALUATION" title="Record test run" onclose={cancel}>
  <div class="stack-form">
    <p class="form-note">{suite.name} · v{suite.version} · {suite.case_count} cases. Saves this evaluation using recorded responses only. Skipped reviews stay inconclusive.</p>
    <label>
      <span>Release or build (optional)</span>
      <input type="text" bind:value={label} disabled={busy} placeholder="2.4.0-rc.1" aria-invalid={!!labelError} />
    </label>
    {#if labelError}<p role="alert" class="form-error">{labelError}</p>{/if}
    {#if item}
      <label>
        <span>Content review · {pending} pending</span>
        <select bind:value={index} disabled={busy}>
          {#each checks as row, i}
            <option value={i}>{i + 1}. {row.identity_name} · {row.original_request_id.slice(0, 8)} · {row.method} {row.host} · {reviews[row.evidence_request_id!] ?? 'pending'}</option>
          {/each}
        </select>
      </label>
      <div class="criterion">
        <strong>{expectationLabel(item)} · {ownershipLabels[item.ownership]}</strong>
        <p>{item.content_check || 'Verify that the response respects the selected ownership boundary.'}</p>
        <small>Request {item.original_request_id.slice(0, 8)} · Captured {item.observed_at ? new Date(item.observed_at).toLocaleString() : '—'}</small>
      </div>
      {#await response}
        <p class="form-note">Opening the saved response…</p>
      {:then saved}
        {#if saved}
          <div>
            <code>{item.method} {item.host}{saved.path} · HTTP {item.status}</code>
            <span class="eyebrow">SAVED RESPONSE BODY · RECOGNIZED SECRETS REDACTED</span>
            <pre>{saved.response_body || '(empty body)'}</pre>
          </div>
          <label>
            <span>Does the saved content meet the expectation?</span>
            <select value={reviews[item.evidence_request_id!] ?? ''} disabled={busy} onchange={(event) => decide(event.currentTarget.value)}>
              <option value="">Unreviewed</option>
              <option value="match">Yes, matches</option>
              <option value="mismatch">No, differs</option>
            </select>
          </label>
        {/if}
      {:catch cause}
        <p class="form-error" role="alert">{cause.message}</p>
      {/await}
      {#if checks.length > 1}
        <div class="card-actions">
          <button class="button secondary" type="button" disabled={busy || index === 0} onclick={() => index--}>Previous</button>
          <button class="button secondary" type="button" disabled={busy || index === checks.length - 1} onclick={() => index++}>Next</button>
        </div>
      {/if}
    {/if}
    {#if error}<p class="form-error" role="alert">{error}</p>{/if}
    <div class="dialog-actions">
      <button class="button secondary" type="button" disabled={busy} onclick={cancel}>Cancel</button>
      <button class="button primary" type="button" disabled={busy || !!labelError} onclick={() => onrecord(reviews, label)}>Save run</button>
    </div>
  </div>
</DialogShell>

<style>
  .stack-form > * { min-width: 0; overflow-wrap: anywhere; }
  .criterion { font-size: var(--body); }
  .criterion p { line-height: 1.5; }
  .criterion small, code { display: block; margin: 0.35rem 0; color: var(--muted); font-size: var(--control); }
  pre {
    padding: 0.8rem;
    margin-bottom: 0;
    max-height: 28vh;
    overflow: auto;
    background: var(--bg);
    border: 1px solid var(--border);
    white-space: pre-wrap;
    font-size: var(--control);
  }
</style>
