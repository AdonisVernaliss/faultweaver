<script lang="ts">
  import Icon from './Icon.svelte';
  import { onMount } from 'svelte';

  import { api } from '../api';
  import {
    MAX_CASES, casePolicy, comparisonPair, ownershipLabels, runPayload, updateCases,
    type CasePolicy, type Review, type RunComparison, type RunDetail, type Suite, type SuiteSummary
  } from '../suites';
  import type { AuthorizationMatrix as Matrix } from '../types';
  import AuthorizationMatrix from './AuthorizationMatrix.svelte';
  import DialogShell from './DialogShell.svelte';
  import SuiteComparison from './SuiteComparison.svelte';
  import SuiteResults from './SuiteResults.svelte';
  import SuiteRunDialog from './SuiteRunDialog.svelte';

  let { engagementId, matrix, view, onview, onopen, onrefresh }: {
    engagementId: string;
    matrix: Matrix;
    view: 'matrix' | 'test-suites';
    onview: (view: 'matrix' | 'test-suites') => void;
    onopen: (id: string) => void;
    onrefresh: () => Promise<void>;
  } = $props();

  const base = $derived(`engagements/${engagementId}/test-suites`);
  const matrixView = $derived(view === 'matrix');
  const paths = $derived(new Map(matrix.rows.map(row => [row.original_request_id, row.path])));
  let suites = $state<SuiteSummary[]>([]);
  let suite = $state<Suite | null>(null);
  let run = $state<RunDetail | null>(null);
  let historyUnavailable = $state(false);
  let comparison = $state<RunComparison | null>(null);
  let busy = $state(false);
  let error = $state('');
  let dialog = $state<'new' | 'rename' | 'case' | 'run' | null>(null);
  let name = $state('');
  let index = $state(-1);
  let draft = $state<CasePolicy>({
    original_request_id: '', identity_id: '', expected: 'allow',
    exact_status: null, ownership: 'any', content_check: ''
  });
  let exact = $state<number | undefined>();
  const exactValid = $derived(exact === undefined ||
    (draft.expected === 'allow' ? exact >= 200 && exact < 300 : [401, 403, 404].includes(exact)));

  onMount(() => { void refresh(false); });

  async function perform(action: () => Promise<void>) {
    if (busy) return;
    busy = true;
    error = '';
    try {
      await action();
      dialog = null;
    } catch (cause) {
      error = cause instanceof Error ? cause.message : 'Could not update the suite';
    } finally {
      busy = false;
    }
  }

  async function select(id: string, selectedRun: RunDetail | null = null) {
    const current = id ? await api<Suite>(`${base}/${id}`) : null;
    suite = current;
    run = selectedRun;
    historyUnavailable = false;
    comparison = null;
  }

  function refresh(reloadMatrix = true) {
    return perform(async () => {
      const [items] = await Promise.all([api<SuiteSummary[]>(base), reloadMatrix ? onrefresh() : undefined]);
      const id = items.find(entry => entry.id === suite?.id)?.id ?? items[0]?.id ?? '';
      await select(id, historyUnavailable && id === suite?.id ? run : null);
      suites = items;
    });
  }

  function openCase(original = '', identity = '', position = -1) {
    error = '';
    name = '';
    index = position;
    draft = suite && index >= 0 ? casePolicy(suite.cases[index]) : {
      original_request_id: original, identity_id: identity, expected: 'allow',
      exact_status: null, ownership: 'any', content_check: ''
    };
    exact = draft.exact_status ?? undefined;
    dialog = 'case';
  }

  function openName(mode: 'new' | 'rename') {
    error = '';
    name = mode === 'rename' ? suite!.name : '';
    dialog = mode;
  }

  async function persist(method: 'POST' | 'PUT' | 'PATCH', data: object) {
    const path = method === 'POST' ? base : `${base}/${suite!.id}`;
    const saved = await api<Suite>(path, { method, body: JSON.stringify(data) });
    suite = saved;
    run = null;
    historyUnavailable = false;
    comparison = null;
    suites = [saved, ...suites.filter(item => item.id !== saved.id)];
  }

  function save(event: SubmitEvent) {
    event.preventDefault();
    void perform(async () => {
      if (dialog === 'new') return persist('POST', { name });
      const cases = dialog === 'case'
        ? updateCases(suite?.cases ?? [], index, { ...draft, exact_status: exact ?? null })
        : suite!.cases.map(casePolicy);
      if (!suite) return persist('POST', { name, cases });
      await persist('PUT', { version: suite.version, name: dialog === 'rename' ? name : suite.name, cases });
    });
  }

  function remove(position: number) {
    if (!suite || !window.confirm('Remove this test case? Saved runs will remain unchanged.')) return;
    const { version, name, cases } = suite;
    void perform(() => persist('PUT', { version, name, cases: updateCases(cases, position, null) }));
  }

  function history(id: string) {
    void perform(async () => {
      run = id ? await api<RunDetail>(`${base}/${suite!.id}/runs/${id}`) : null;
    });
  }

  function compare(baselineId: string, currentId: string) {
    void perform(async () => {
      const query = new URLSearchParams({ baseline_id: baselineId });
      comparison = await api<RunComparison>(`${base}/${suite!.id}/runs/${currentId}/compare?${query}`);
    });
  }

  function record(reviews: Record<string, Review>, label: string) {
    void perform(async () => {
      if (!suite) return;
      const saved = await api<RunDetail>(`${base}/${suite.id}/runs`, {
        method: 'POST', body: JSON.stringify(runPayload(suite, reviews, label))
      });
      // A different tab may have recorded another run since the preview loaded.
      try {
        await select(suite.id, saved);
      } catch {
        // The write succeeded. Keep the result open and retry only the read on Refresh.
        run = saved;
        historyUnavailable = true;
      }
    });
  }

  function close() {
    if (!busy) dialog = null;
  }
</script>

<section class="workspace-page" aria-labelledby="suite-title">
  <header class="workspace-header">
    <div>
      <span class="eyebrow">AUTHORIZATION TESTING</span>
      <h1 id="suite-title">{matrixView ? 'Authorization matrix' : 'Test suites'}</h1>
      <p>{matrixView
        ? 'Latest saved responses by request and identity. Set an expectation to include a cell in a suite.'
        : comparison ? 'Compare saved runs from one suite. Only fresh observations under matching policies and identities count toward regressions.'
        : 'Check access policies against saved responses. Recording a run sends no traffic to the application.'}</p>
    </div>
    <button class="button secondary" type="button" onclick={() => onview(matrixView ? 'test-suites' : 'matrix')}>
      {matrixView ? 'Test suites' : 'Auth matrix'} <Icon name="arrow" />
    </button>
  </header>

  <div class="tools">
    {#if suites.length}
      <label class="stack-form">
        <select aria-label="Selected test suite" disabled={busy} value={suite?.id}
          onchange={(event) => {
            const id = event.currentTarget.value;
            event.currentTarget.value = suite?.id ?? '';
            void perform(() => select(id));
          }}>
          {#each suites as entry}
            <option value={entry.id}>{entry.archived ? 'Archived · ' : ''}{entry.name} · {entry.case_count} cases</option>
          {/each}
        </select>
      </label>
    {/if}
    <button class="button secondary" type="button" disabled={busy} onclick={() => openName('new')}><Icon name="plus" /> New suite</button>
    <button class="button secondary" type="button" disabled={busy} onclick={() => refresh()}>Refresh</button>
    {#if !matrixView && suite}
      {@const pair = comparisonPair(suite.runs, run?.id)}
      {#if comparison}
        <button class="button secondary end" type="button" disabled={busy} onclick={() => { comparison = null; error = ''; }}>
          {run ? 'Back to run' : 'Back to preview'}
        </button>
      {:else if pair}
        <button class="button secondary" type="button" disabled={busy || historyUnavailable} onclick={() => compare(...pair)}>Compare runs</button>
      {/if}
      {#if !comparison && !run}
        {#if !suite.archived}
          <button class="button secondary" type="button" disabled={busy} onclick={() => openName('rename')}>Rename</button>
        {/if}
        <button class="button secondary" type="button" disabled={busy}
          onclick={() => perform(() => persist('PATCH', { version: suite!.version, archived: !suite!.archived }))}>
          {suite.archived ? 'Restore' : 'Archive'}
        </button>
        {#if !suite.archived}
          <button class="button secondary end" type="button" disabled={busy || !matrix.rows.length || suite.case_count >= MAX_CASES}
            onclick={() => openCase()}><Icon name="plus" /> Add case</button>
          <button class="button primary" type="button" disabled={busy || !suite.case_count}
            onclick={() => { error = ''; dialog = 'run'; }}>Record run</button>
        {/if}
      {:else if !comparison}
        <button class="button secondary end" type="button" disabled={busy} onclick={() => history('')}>Back to preview</button>
      {/if}
    {/if}
  </div>
  {#if error && !dialog}<p class="form-error" role="alert">{error}</p>{/if}
  {#if suite?.archived && (matrixView || (!run && !comparison))}
    <p class="form-note">Archived suite. Restore it in Test suites to edit cases or record a run.</p>
  {/if}
  {#if matrixView}
    <AuthorizationMatrix {matrix} cases={suite?.cases ?? []} {onopen} onedit={openCase} editable={!busy && !suite?.archived} />
  {:else if suite && comparison}
    <SuiteComparison runs={suite.runs} {comparison} {paths} {busy} {onopen} oncompare={compare} />
  {:else if suite}
    {#if !matrix.rows.length && !run}<p class="form-note">Import a request before adding a case.</p>{/if}
    {#key run?.id ?? suite.id}
      <SuiteResults {suite} {run} {paths} {busy} {historyUnavailable} {onopen} onedit={openCase} onremove={remove} onhistory={history} />
    {/key}
  {:else if busy}
    <p class="form-note" role="status">Loading test suites…</p>
  {:else if !error}
    <div class="empty-workspace">
      <span class="empty-glyph"><Icon name="test-suites" size={26} /></span>
      <strong>No test suites yet</strong>
      <p>Create a suite to group access expectations or choose a cell in the authorization matrix.</p>
    </div>
  {/if}
</section>

{#if dialog === 'run' && suite}
  <SuiteRunDialog {suite} {engagementId} {busy} {error} onclose={close} onrecord={record} />
{:else if dialog}
  <DialogShell eyebrow="AUTHORIZATION TESTING" onclose={close}
    title={dialog === 'case' ? (index < 0 ? 'Add test case' : 'Edit test case') : (dialog === 'new' ? 'New test suite' : 'Rename test suite')}>
    <form class="stack-form" onsubmit={save}>
      {#if dialog !== 'case' || !suite}
        <label>
          <span>Suite name</span>
          <input type="text" required maxlength="160" bind:value={name} placeholder="Billing permissions" />
        </label>
      {/if}
      {#if dialog === 'case'}
        {#if suite}<p class="form-note">{suite.name} · v{suite.version}</p>{/if}
        <label>
          <span>Original request</span>
          <select required bind:value={draft.original_request_id}>
            <option value="">Choose a request…</option>
            {#each matrix.rows as row}
              <option value={row.original_request_id}>{row.method} {row.host}{row.path} · {row.original_request_id.slice(0, 8)}</option>
            {/each}
          </select>
        </label>
        <div class="fields">
          <label>
            <span>Identity</span>
            <select required bind:value={draft.identity_id}>
              <option value="">Choose an identity…</option>
              {#each matrix.identities as identity}
                <option value={identity.id}>{identity.name}</option>
              {/each}
            </select>
          </label>
          <label>
            <span>Resource ownership</span>
            <select bind:value={draft.ownership}>
              {#each Object.entries(ownershipLabels) as [value, label]}<option {value}>{label}</option>{/each}
            </select>
          </label>
        </div>
        <div class="fields">
          <label>
            <span>Expected access</span>
            <select bind:value={draft.expected} onchange={() => exact = undefined}>
              <option value="allow">Allow · 2xx</option>
              <option value="deny">Deny · 401/403</option>
            </select>
          </label>
          <label>
            <span>Exact HTTP status (optional)</span>
            <input type="number" bind:value={exact} min="200" max="404" step="1"
              placeholder={draft.expected === 'allow' ? '200–299' : '401, 403 or 404'} />
          </label>
        </div>
        {#if !exactValid}<p class="form-error" role="alert">Choose a status that matches the expected access.</p>{/if}
        <label>
          <span>Content check (optional)</span>
          <textarea rows="2" maxlength="400" bind:value={draft.content_check} placeholder="Only this member’s invoices are visible."></textarea>
        </label>
        <p class="form-note">Specific ownership or a content check requires manual review of the saved response. Keep credentials out of case descriptions.</p>
      {/if}
      {#if error}<p class="form-error" role="alert">{error}</p>{/if}
      <div class="dialog-actions">
        <button class="button secondary" type="button" disabled={busy} onclick={close}>Cancel</button>
        <button class="button primary" type="submit" disabled={busy || (dialog === 'case' && !exactValid) || ((dialog !== 'case' || !suite) && !name.trim())}>
          {dialog === 'new' ? 'Create suite' : dialog === 'case' ? 'Save case' : 'Save name'}
        </button>
      </div>
    </form>
  </DialogShell>
{/if}

<style>
  .tools { display: flex; align-items: center; flex-wrap: wrap; gap: 0.5rem; margin: 0 0 1.25rem; }
  .tools label { min-width: 0; max-width: min(100%, 23rem); }
  .tools select { min-height: 36px; }
  .end { margin-left: auto; }
  .fields { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.75rem; }
  .stack-form label, .stack-form > * { min-width: 0; overflow-wrap: anywhere; }
  section > .form-note { margin: 0 0 1rem; }
  @media (max-width: 780px) {
    .tools label { flex-basis: 100%; max-width: 100%; }
    .end { margin-left: 0; }
    .fields { grid-template-columns: minmax(0, 1fr); }
  }
  @media (max-width: 560px) {
    .tools select { min-height: 42px; }
    .tools .button { flex: 1 0 auto; }
  }
</style>
