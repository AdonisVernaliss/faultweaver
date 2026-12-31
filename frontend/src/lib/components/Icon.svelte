<script module lang="ts">
  const paths = {
    assessments: 'M4 12a8 8 0 1 1 16 0 8 8 0 1 1-16 0M12 12l5-5M12 2v4M2 12h4M12 18v4M18 12h4',
    requests: 'M3 7h17l-4-4m4 4-4 4M21 17H4l4 4m-4-4 4-4',
    'attack-surface': 'M9 3h6v5H9zM2 16h7v5H2zM15 16h7v5h-7zM12 8v4m-6.5 4v-4h13v4',
    identities: 'M4 21v-2a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v2M8 6.5a4 4 0 1 0 8 0 4 4 0 1 0-8 0',
    matrix: 'M3 3h18v18H3zM3 9h18M3 15h18M9 3v18M15 3v18',
    'test-suites': 'M4 4h16v16H4zM8 12l3 3 5-6',
    candidates: 'M10 17a7 7 0 1 0 0-14 7 7 0 1 0 0 14Zm5-2 6 6M10 7v3m0 3h.01',
    findings: 'M12 2 22 20H2L12 2Zm0 7v4m0 3.5h.01',
    evidence: 'M3 5h7l2 3h9v12H3zM8 14h8m-8 3h5',
    retests: 'M20 8a8.5 8.5 0 1 0 .2 8M20 3v5h-5M8 12l3 3 5-6',
    'attack-chains': 'M10 14a5 5 0 0 1 .2-7l3-3a5 5 0 0 1 7 7L18 13M14 10a5 5 0 0 1-.2 7l-3 3a5 5 0 0 1-7-7L6 11',
    reports: 'M5 2.5h9L19 8v13.5H5zM14 3v5h5M9 12h6m-6 4h6',
    menu: 'M3 5h18M3 12h18M3 19h18',
    close: 'M5 5l14 14M19 5 5 19',
    plus: 'M12 4v16M4 12h16',
    play: 'M6 3l14 9-14 9z',
    up: 'M12 21V3m-7 7 7-7 7 7',
    down: 'M12 3v18m-7-7 7 7 7-7',
    open: 'M6 18 18 6M6 6h12v12',
    search: 'M10 17a7 7 0 1 0 0-14 7 7 0 1 0 0 14Zm5-2 6 6',
    scope: 'M12 2 4 5v6c0 5 3 8 8 11 5-3 8-6 8-11V5zM8.5 11l2.5 2.5L16 8',
    check: 'M4 12l5 5L20 6',
    arrow: 'M3 12h18m-7-7 7 7-7 7'
  };
</script>

<script lang="ts">
  let { name, size = 16 }: { name: keyof typeof paths; size?: number } = $props();
</script>

<svg class="icon" aria-hidden="true" width={size} height={size} viewBox="0 0 24 24"
  fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
  <path d={paths[name]} />
</svg>
