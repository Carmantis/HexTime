import { expect, test } from '@playwright/test';

import { go, signIn, useEnglish } from './helpers';

test('the period report downloads as a PDF', async ({ page }) => {
  await signIn(page, 'liisa@example.org');
  await useEnglish(page);
  await go(page, 'Reports');
  // The demo data is the last five weekdays: a year always contains them.
  await page.getByRole('tab', { name: 'Year' }).click();

  await page.getByRole('button', { name: 'Export PDF' }).click();
  // Every project starts picked: the whole period's report.
  const dialog = page.getByRole('dialog', { name: "Choose the report's projects" });
  await expect(dialog.getByRole('checkbox', { name: 'All projects' })).toBeChecked();
  const download = page.waitForEvent('download');
  await dialog.getByRole('button', { name: 'Create PDF' }).click();

  expect((await download).suggestedFilename()).toMatch(/^hextime-.*\.pdf$/);
  await expect(dialog).toBeHidden();
});

test('the period PDF covers only the picked projects', async ({ page }) => {
  await signIn(page, 'liisa@example.org');
  await useEnglish(page);
  await go(page, 'Reports');
  await page.getByRole('tab', { name: 'Year' }).click();

  await page.getByRole('button', { name: 'Export PDF' }).click();
  const dialog = page.getByRole('dialog', { name: "Choose the report's projects" });
  await dialog.getByRole('checkbox', { name: 'All projects' }).uncheck();
  // Nothing picked, nothing to make.
  await expect(dialog.getByRole('button', { name: 'Create PDF' })).toBeDisabled();
  await dialog.getByRole('checkbox', { name: /Liisan omat/ }).check();

  const request = page.waitForRequest((r) => r.url().includes('/exports/pdf'));
  const download = page.waitForEvent('download');
  await dialog.getByRole('button', { name: 'Create PDF' }).click();

  const url = new URL((await request).url());
  expect(url.searchParams.getAll('project')).toHaveLength(1);
  expect((await download).suggestedFilename()).toMatch(/^hextime-.*\.pdf$/);
});

test('cancelling the project dialog makes no PDF', async ({ page }) => {
  await signIn(page, 'liisa@example.org');
  await useEnglish(page);
  await go(page, 'Reports');
  await page.getByRole('tab', { name: 'Year' }).click();

  await page.getByRole('button', { name: 'Export PDF' }).click();
  const dialog = page.getByRole('dialog', { name: "Choose the report's projects" });
  await dialog.getByRole('button', { name: 'Cancel' }).click();

  await expect(dialog).toBeHidden();
  await expect(page.getByRole('button', { name: 'Export PDF' })).toBeEnabled();
});

test('the team report shows each member and downloads', async ({ page }) => {
  await signIn(page, 'mikko@example.org');
  await useEnglish(page);
  await go(page, 'Reports');
  await page.getByRole('tab', { name: 'Year' }).click();
  await page.getByLabel('Whose hours').selectOption({ label: 'Team: Verkkotiimi' });

  await expect(page.getByRole('heading', { name: 'Hours by member' })).toBeVisible();
  await page.getByRole('button', { name: 'Team PDF' }).click();
  const download = page.waitForEvent('download');
  await page
    .getByRole('dialog', { name: "Choose the report's projects" })
    .getByRole('button', { name: 'Create PDF' })
    .click();

  expect((await download).suggestedFilename()).toMatch(/^hextime-verkkotiimi-.*\.pdf$/);
});
