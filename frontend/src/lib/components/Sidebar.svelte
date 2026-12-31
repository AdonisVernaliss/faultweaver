<script lang="ts">
  import { innerWidth } from 'svelte/reactivity/window';

  import type { WorkspaceView } from '../types';
  import Icon from './Icon.svelte';

  let {
    assessmentCount, requestCount, attackSurfaceCount, identityCount, candidateCount,
    findingCount, evidenceCount, retestCount, attackChainCount, activeView, onview, oncreate
  }: {
    assessmentCount: number;
    requestCount: number;
    attackSurfaceCount: number;
    identityCount: number;
    candidateCount: number;
    findingCount: number;
    evidenceCount: number;
    retestCount: number;
    attackChainCount: number;
    activeView: WorkspaceView;
    onview: (view: WorkspaceView) => void;
    oncreate: () => void;
  } = $props();

  const compact = $derived((innerWidth.current ?? Infinity) <= 900);
  let drawer = $state<HTMLDialogElement>();
  const sections = $derived([
    { title: 'Workspace', items: [
      ['assessments', 'Assessment Runs', assessmentCount],
      ['requests', 'Requests', requestCount],
      ['attack-surface', 'Attack Surface', attackSurfaceCount]
    ] },
    { title: 'Access control', items: [
      ['identities', 'Identities', identityCount],
      ['matrix', 'Auth matrix', null],
      ['test-suites', 'Test suites', null]
    ] },
    { title: 'Review', items: [
      ['candidates', 'Candidates', candidateCount],
      ['findings', 'Findings', findingCount],
      ['evidence', 'Evidence', evidenceCount],
      ['retests', 'Retests', retestCount],
      ['attack-chains', 'Attack Chains', attackChainCount],
      ['reports', 'Report', null]
    ] }
  ] as const);
</script>

{#snippet navigation()}
  <div class="brand-block">
    <svg aria-hidden="true" width="32" height="32" viewBox="0 0 32 32" fill="none" stroke-width="2.5">
      <path d="M2 6h27M2 15h20M2 24h12" stroke="var(--accent)" />
      <path d="m21 19 6 5-6 5" stroke="var(--text)" />
    </svg>
    <strong>Faultweaver</strong>
    {#if compact}
      <button class="icon-button" type="button" aria-label="Close navigation" onclick={() => drawer?.close()}>
        <Icon name="close" size={18} />
      </button>
    {/if}
  </div>
  <button class="button secondary create-engagement" id={compact ? undefined : 'workspace-actions'}
    type="button" onclick={() => { drawer?.close(); oncreate(); }}>
    <Icon name="plus" /> New engagement
  </button>
  <nav aria-label="Engagement workspace">
    {#each sections as section}
      <div class="nav-group">
        <span class="section-label">{section.title}</span>
        {#each section.items as [view, label, count]}
          <button class="nav-item" type="button" aria-label={label} aria-current={activeView === view ? 'page' : undefined}
            onclick={() => { drawer?.close(); onview(view); }}>
            <Icon name={view} size={18} />
            <span>{label}</span>
            {#if count !== null}<span class="nav-count">{count}</span>{/if}
          </button>
        {/each}
      </div>
    {/each}
  </nav>
  <div class="sidebar-footer">
    <span class="connection-dot"></span>
    <div><strong>Local engine</strong><small>No cloud connection</small></div>
  </div>
{/snippet}

{#if compact}
  <button class="icon-button menu-trigger" id="workspace-actions" aria-label="Open navigation" type="button" aria-haspopup="dialog"
    onclick={() => drawer?.showModal()}>
    <Icon name="menu" size={20} />
  </button>
  <dialog class="nav-drawer" bind:this={drawer} aria-label="Workspace navigation" closedby="any">
    <div class="sidebar">{@render navigation()}</div>
  </dialog>
{:else}
  <aside class="sidebar">{@render navigation()}</aside>
{/if}
