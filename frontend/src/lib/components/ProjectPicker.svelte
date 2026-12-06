<script lang="ts">
  /**
   * Asked before a PDF is made: which of the period's projects it covers.
   * Every project starts picked, so pressing Export straight away gives the
   * same report as before.
   */
  import { FileDown } from '@lucide/svelte';
  import { untrack } from 'svelte';

  import Button from '$lib/components/Button.svelte';
  import Modal from '$lib/components/Modal.svelte';
  import { formatDuration } from '$lib/format';
  import { locale, t } from '$lib/i18n/index.svelte';
  import { projectsToSend, type ProjectOption } from '$lib/reportProjects';

  interface Props {
    title: string;
    options: ProjectOption[];
    onclose: () => void;
    /** The picked keys, or undefined when every project is picked. */
    onexport: (projects: string[] | undefined) => void;
  }

  let { title, options, onclose, onexport }: Props = $props();

  // Every project picked when the dialog opens; untrack() marks the read as
  // a deliberate one-time capture. A pick no longer offered is never sent.
  let picked = $state(untrack(() => new Set(options.map((option) => option.key))));

  const allPicked = $derived(options.every((option) => picked.has(option.key)));

  function toggle(key: string, on: boolean): void {
    const next = new Set(picked);
    if (on) next.add(key);
    else next.delete(key);
    picked = next;
  }

  function toggleAll(): void {
    picked = allPicked ? new Set() : new Set(options.map((option) => option.key));
  }

  function confirm(): void {
    onexport(
      projectsToSend(
        options.map((option) => option.key),
        picked,
      ),
    );
  }
</script>

<Modal {title} {onclose}>
  <p class="help">{t('reports.pickProjectsHelp')}</p>
  <label class="row all">
    <input
      type="checkbox"
      checked={allPicked}
      indeterminate={!allPicked && picked.size > 0}
      onchange={toggleAll}
    />
    <span class="name">{t('reports.pickAllProjects')}</span>
  </label>
  <ul class="list">
    {#each options as option (option.key)}
      <li>
        <label class="row">
          <input
            type="checkbox"
            checked={picked.has(option.key)}
            onchange={(event) => toggle(option.key, event.currentTarget.checked)}
          />
          <span
            class="swatch"
            class:empty={!option.color}
            style:background-color={option.color ?? undefined}
          ></span>
          <span class="name" class:muted={option.key === 'none'}>{option.name}</span>
          <span class="hours">{formatDuration(option.total_seconds, locale.current)}</span>
        </label>
      </li>
    {/each}
  </ul>

  {#snippet footer()}
    <span class="count">
      {t('reports.pickedCount', { n: picked.size, total: options.length })}
    </span>
    <Button variant="ghost" onclick={onclose}>{t('reports.cancel')}</Button>
    <Button variant="primary" onclick={confirm} disabled={picked.size === 0}>
      <FileDown size={16} />
      {t('reports.exportPicked')}
    </Button>
  {/snippet}
</Modal>

<style>
  .help {
    margin-bottom: var(--space-3);
    font-size: var(--text-sm);
    color: var(--color-text-muted);
  }

  .list {
    display: flex;
    flex-direction: column;
    list-style: none;
  }

  .row {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    padding: var(--space-2) 0;
    font-size: var(--text-sm);
    color: var(--color-text);
    cursor: pointer;
  }

  .all {
    border-bottom: 1px solid var(--color-border);
    font-weight: 600;
  }

  li + li .row {
    border-top: 1px solid var(--color-border-light);
  }

  /* The project's colour as a thin bar, as elsewhere. */
  .swatch {
    flex: none;
    width: 3px;
    height: 16px;
    border-radius: 2px;
  }

  .swatch.empty {
    background-color: var(--color-text-muted);
    opacity: 0.4;
  }

  .name {
    flex: 1;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .muted {
    color: var(--color-text-muted);
  }

  .hours {
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
    color: var(--color-text-muted);
  }

  /* The count takes the free space; the buttons sit right. */
  .count {
    margin-right: auto;
    font-size: var(--text-xs);
    color: var(--color-text-muted);
  }
</style>
