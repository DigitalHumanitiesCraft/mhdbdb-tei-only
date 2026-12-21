import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

// Prüfseite #139 für eine Stichprobe der Bedeutungen in COR_M11 (scripts/review/build-139-pruefseite.py).
// Speichern, Import und Bericht prüft review-560-wortreste.spec.js an demselben Format.
const ordner = resolve(import.meta.dirname, '../../ingest/cor/phase3');
const url = pathToFileURL(resolve(ordner, 'pruefseite-139-m11.html')).href;

test('Jeder Fall aus der CSV hat eine Karte, der Vorschlag ist die erste Antwort und nicht vorausgewählt', async ({ page }) => {
  const zeilen = (await readFile(resolve(ordner, 'faelle-139-m11.csv'), 'utf8')).trim().split(/\r?\n/);
  expect(zeilen[0]).toBe('id;vorschlag');
  const faelle = zeilen.slice(1).map(z => {
    const i = z.indexOf(';');
    return { id: z.slice(0, i), vorschlag: z.slice(i + 1).replace(/^"|"$/g, '') };
  });
  await page.goto(url);
  const karten = await page.locator('article.fall').evaluateAll(els => els.map(k => ({
    id: k.id.replace('fall-', ''),
    optionen: [...k.querySelectorAll('input[type=radio]')].map(r => r.value),
    gewaehlt: k.querySelectorAll('input[type=radio]:checked').length,
    treffer: k.querySelectorAll('.zitat mark').length,
    satz: k.querySelector('.vorschlag .satz').textContent,
  })));
  expect(karten.map(k => [k.id, k.optionen[0]])).toEqual(faelle.map(f => [f.id, f.vorschlag]));
  for (const k of karten) {
    expect(k.gewaehlt, k.id).toBe(0);
    expect(k.treffer, k.id).toBe(1);
    expect(k.satz, k.id).toBe('KI-Vorschlag: ' + k.optionen[0]);
    expect(new Set(k.optionen).size, k.id).toBe(k.optionen.length);
    // zwei Bedeutungen oder mehr, dazu die drei Antworten ohne Bedeutung
    expect(k.optionen.length, k.id).toBeGreaterThanOrEqual(5);
    expect(k.optionen.slice(-3), k.id).toEqual(['Keine dieser Bedeutungen passt', 'Das Lemma ist hier falsch', 'Unklar']);
  }
});

test('Eine Antwort steht mit Stand im JSON-Export', async ({ page }) => {
  await page.goto(url);
  const karte = page.locator('article.fall').first();
  const wert = await karte.locator('input[type=radio]').nth(1).getAttribute('value');
  await karte.locator('input[type=radio]').nth(1).check();
  await karte.locator('.stand-wahl button[data-stand="entschieden"]').click();
  const wait = page.waitForEvent('download');
  await page.locator('#export-json').click();
  const d = JSON.parse(await readFile(await (await wait).path(), 'utf8'));
  expect(d.kennung).toBe('mhdbdb-139-m11-bedeutungen');
  expect(d.antworten[0]).toMatchObject({ stand: 'entschieden', antwort: wert });
});
