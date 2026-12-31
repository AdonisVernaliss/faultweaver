<script lang="ts">
  import Icon from './Icon.svelte';
  import { formatDuration, requestTarget, sourceLabel } from '../format';
  import type { ExchangeSummary, ExchangeDetail, Identity } from '../types';

  let {
    requests,
    selected,
    loadingDetail,
    replaying,
    identities,
    total,
    filter,
    sourceFilter,
    loadingRequests,
    hasMore,
    onfilter,
    onmore,
    onselect,
    onreplay,
    oncompare,
    onsaveevidence,
    onimport
  }: {
    requests: ExchangeSummary[];
    selected: ExchangeDetail | null;
    loadingDetail: boolean;
    replaying: boolean;
    identities: Identity[];
    total: number;
    filter: string;
    sourceFilter: string;
    loadingRequests: boolean;
    hasMore: boolean;
    onfilter: (filter: string, source: string) => void;
    onmore: () => void;
    onselect: (id: string) => void;
    onreplay: () => void;
    oncompare: () => void;
    onsaveevidence: () => void;
    onimport: () => void;
  } = $props();

  let detailTab = $state<'request' | 'response'>('request');
  let representation = $state<'raw' | 'headers'>('raw');

  function rawResponse(exchange: ExchangeDetail): string {
    if (exchange.response_status === null) return 'No response has been captured yet.';
    const status = `HTTP/1.1 ${exchange.response_status}`;
    const headers = exchange.response_headers.map((header) => `${header.name}: ${header.value}`);
    return [status, ...headers, '', exchange.response_body ?? ''].join('\r\n');
  }
</script>

<section class="explorer" id="request-explorer" aria-labelledby="explorer-title">
  <header class="workspace-header">
    <div>
      <span class="eyebrow">HTTP TRAFFIC</span>
      <h1 id="explorer-title">Request Explorer</h1>
      <p>Inspect captured traffic, replay deliberately, and preserve response evidence.</p>
    </div>
    <button class="button primary" type="button" onclick={onimport}><Icon name="plus" /> Import request</button>
  </header>

  <div class="explorer-toolbar">
    <label class="search-field">
      <Icon name="search" size={18} />
      <span class="sr-only">Filter requests</span>
      <input value={filter} oninput={(event) => onfilter(event.currentTarget.value, sourceFilter)} placeholder="Filter method, host, path, or status" />
    </label>
    <label class="source-filter"><span class="sr-only">Filter by import source</span><select value={sourceFilter} onchange={(event) => onfilter(filter, event.currentTarget.value)}><option value="">All sources</option><option value="crawler">Crawler</option><option value="raw_import">Raw HTTP</option><option value="har">HAR</option><option value="curl">cURL</option><option value="openapi">OpenAPI-generated</option><option value="replay">Replay</option></select></label>
    <div class="toolbar-stats">
      <span aria-live="polite">{#if loadingRequests}Loading…{:else}<strong>{requests.length}</strong> of <strong>{total}</strong> shown{/if}</span>
    </div>
  </div>

  <div class="split-workspace" class:empty-split={!requests.length && !selected && !loadingDetail}>
    <div class="request-list-pane">
      <div class="table-head" aria-hidden="true">
        <span>METHOD</span><span>REQUEST TARGET</span><span>STATUS</span><span>SOURCE</span>
      </div>
      <div class="request-rows">
        {#each requests as request (request.id)}
          <button
            type="button"
            class:active={selected?.id === request.id} aria-current={selected?.id === request.id ? 'true' : undefined}
            class="request-row"
            onclick={() => onselect(request.id)}
          >
            <span class:post={request.method === 'POST'} class="method-badge">{request.method}</span>
            <span class="target-cell"><strong>{requestTarget(request.path, request.query)}</strong><small>{request.host}</small></span>
            <span class="status-code" data-status={request.response_status}>
              {request.response_status ?? '—'}
            </span>
            <span class="source-label">{sourceLabel(request.source)}</span>
          </button>
        {:else}
          <div class="empty-table">
            <span class="empty-glyph"><Icon name="requests" size={26} /></span>
            <strong>{loadingRequests ? 'Loading requests…' : filter || sourceFilter ? 'No matching requests' : 'No traffic imported'}</strong>
            <p>{filter || sourceFilter ? 'Adjust the current filter.' : 'Import a scoped raw HTTP request to begin.'}</p>
            {#if !loadingRequests && !filter && !sourceFilter}
              <button class="button secondary" type="button" onclick={onimport}>Import first request</button>
            {/if}
          </div>
        {/each}
        {#if hasMore && requests.length}
          <button class="button secondary" type="button" onclick={onmore} disabled={loadingRequests}>{loadingRequests ? 'Loading…' : 'Load more requests'}</button>
        {/if}
      </div>
    </div>

    <div class="detail-pane">
      {#if loadingDetail}
        <div class="detail-placeholder"><span class="spinner"></span>Loading request…</div>
      {:else if selected}
        <header class="detail-header">
          <div class="request-identity">
            <span class:post={selected.method === 'POST'} class="method-badge">{selected.method}</span>
            <div><strong>{requestTarget(selected.path, selected.query)}</strong><small>{selected.url}</small></div>
          </div>
          <div class="detail-actions">
            <button class="button ghost" type="button" onclick={onsaveevidence}><Icon name="evidence" /> Save as evidence</button>
            <button class="button ghost" type="button" onclick={oncompare} disabled={identities.length < 2}><Icon name="requests" /> Compare identities</button>
            <button class="button replay" type="button" onclick={onreplay} disabled={replaying}><Icon name="play" /> {replaying ? 'Replaying…' : 'Replay'}</button>
          </div>
        </header>

        <div class="detail-metrics">
          <span><small>STATUS</small><strong data-status={selected.response_status}>{selected.response_status ?? 'Not sent'}</strong></span>
          <span><small>DURATION</small><strong>{formatDuration(selected.response_elapsed_ms)}</strong></span>
          <span><small>AUTH SOURCE</small><strong>{selected.auth_source}</strong></span>
          <span><small>SOURCE</small><strong>{sourceLabel(selected.source)}</strong></span>
        </div>

        <div class="tab-strip">
          <button class:active={detailTab === 'request'} aria-pressed={detailTab === 'request'} type="button" onclick={() => (detailTab = 'request')}>Request</button>
          <button class:active={detailTab === 'response'} aria-pressed={detailTab === 'response'} type="button" onclick={() => (detailTab = 'response')}>Response</button>
          <div class="representation-switch">
            <button class:active={representation === 'raw'} aria-pressed={representation === 'raw'} type="button" onclick={() => (representation = 'raw')}>Raw</button>
            <button class:active={representation === 'headers'} aria-pressed={representation === 'headers'} type="button" onclick={() => (representation = 'headers')}>Headers</button>
          </div>
        </div>

        {#if representation === 'raw'}
          <pre class="http-view">{detailTab === 'request' ? selected.raw_request : rawResponse(selected)}</pre>
        {:else}
          <div class="header-grid">
            {#each detailTab === 'request' ? selected.request_headers : selected.response_headers as header}
              <code>{header.name}</code><span>{header.value}</span>
            {:else}
              <p>No headers captured.</p>
            {/each}
          </div>
        {/if}

        <footer class="detail-footer">
          <span>{selected.id.slice(0, 8)}</span>
          {#if selected.response_truncated}<strong>Response truncated at safety limit</strong>{/if}
          {#if selected.parent_exchange_id}<span>Replay of {selected.parent_exchange_id.slice(0, 8)}</span>{/if}
        </footer>
      {:else}
        <div class="detail-placeholder"><span class="empty-glyph"><Icon name="requests" size={26} /></span>Select a request to inspect it.</div>
      {/if}
    </div>
  </div>
</section>
