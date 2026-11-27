import { test, expect } from '@playwright/test';
import { readFile, writeFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

// Prueft den Fragebogen fuer Silvan Wagner (#147) als lokale Datei, ohne Server.
// Erzeugt von scripts/ingest/bre/25-silvan-blatt.py; nach einer Aenderung am Template neu bauen.
const url = pathToFileURL(resolve(import.meta.dirname, '../../ingest/bre/pruefung/silvan-blatt.html')).href;
const KARTEN = 29;
const STELLEN = 87;

test.beforeEach(async ({ page }) => {
  await page.goto(url);
  await page.evaluate(() => localStorage.clear());
  await page.reload();
});
async function exported(page) {
  const wait = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Antworten als Datei sichern', exact: true }).click();
  const download = await wait;
  return JSON.parse(await readFile(await download.path(), 'utf8'));
}

test('alle Karten, nichts vorausgewaehlt, Export ohne Antworten', async ({ page }) => {
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.reload();
  await expect(page.locator('[data-case]')).toHaveCount(KARTEN);
  await expect(page.locator('input[type=radio]:checked')).toHaveCount(0);
  await expect(page.locator('#anzahl')).toHaveText(String(KARTEN));
  await expect(page.locator('#stellen')).toHaveText(String(STELLEN));
  const out = await exported(page);
  expect(out.schema).toBe('mhdbdb-bre-147-silvan-v1');
  expect(out.decisions).toHaveLength(KARTEN);
  expect(out.decisions.every(d => d.status === 'unreviewed' && d.wahl === '' && d.antwort === '')).toBe(true);
  expect(errors).toEqual([]);
});

test('Festhalten braucht Name und Antwort, Offen lassen braucht nur den Namen', async ({ page }) => {
  const karte = page.locator('[data-case]').first();
  await karte.getByRole('button', { name: 'Antwort festhalten' }).click();
  await expect(karte.locator('.feedback')).toContainText('Name');
  await page.locator('#reviewer').fill('Test Person');
  await karte.getByRole('button', { name: 'Antwort festhalten' }).click();
  await expect(karte.locator('.feedback')).toContainText('Antwort anklicken');
  await karte.locator('input[type=radio]').first().check();
  await karte.getByRole('button', { name: 'Antwort festhalten' }).click();
  await expect(karte).toHaveAttribute('data-status', 'decided');
  const zweite = page.locator('[data-case]').nth(1);
  await zweite.getByRole('button', { name: 'Offen lassen' }).click();
  await expect(zweite).toHaveAttribute('data-status', 'open');
  await expect(page.locator('#progressText')).toContainText('1 festgehalten, 1 offen gelassen');
});

test('andere Angabe verlangt Text, Aenderung faellt auf Entwurf, Export und Import', async ({ page }) => {
  await page.locator('#reviewer').fill('Test Person');
  const karte = page.locator('[data-case]').first();
  await karte.locator('input[type=radio][value=frei]').check();
  await karte.getByRole('button', { name: 'Antwort festhalten' }).click();
  await expect(karte.locator('.feedback')).toContainText('Wort eintragen');
  await karte.locator('input.frei').fill('dannoch');
  await karte.getByRole('button', { name: 'Antwort festhalten' }).click();
  await expect(karte).toHaveAttribute('data-status', 'decided');
  await karte.locator('textarea').fill('Begründung');
  await expect(karte).toHaveAttribute('data-status', 'draft');
  await karte.getByRole('button', { name: 'Antwort festhalten' }).click();
  const out = await exported(page);
  const d = out.decisions[0];
  expect(d.status).toBe('decided');
  expect(d.antwort).toBe('dannoch');
  expect(d.anmerkung).toBe('Begründung');
  // Import in eine leere Seite
  const datei = resolve(import.meta.dirname, '../../temp/silvan-test.json');
  await writeFile(datei, JSON.stringify(out));
  await page.evaluate(() => localStorage.clear());
  await page.reload();
  await expect(page.locator('[data-case][data-status=decided]')).toHaveCount(0);
  await page.locator('#importFile').setInputFiles(datei);
  await expect(page.locator('[data-case][data-status=decided]')).toHaveCount(1);
  await expect(page.locator('#reviewer')).toHaveValue('Test Person');
});

test('eine fremde Datei wird abgelehnt', async ({ page }) => {
  const datei = resolve(import.meta.dirname, '../../temp/silvan-fremd.json');
  await writeFile(datei, JSON.stringify({ schema: 'anders', issue: 147 }));
  let meldung = '';
  page.on('dialog', async dlg => { meldung = dlg.message(); await dlg.accept(); });
  await page.locator('#importFile').setInputFiles(datei);
  await expect.poll(() => meldung).toContain('gehört nicht zu dieser Seite');
});
