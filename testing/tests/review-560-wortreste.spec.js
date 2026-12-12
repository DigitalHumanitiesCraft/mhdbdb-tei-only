import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

// Prüfseite #560 für die Wortreste am Lemma abc (ingest/wzb/560-wortreste/pruefseite-560-wortreste.html):
// eine Karte je Token, die Fallzahl kommt aus faelle.csv neben der Seite, nicht aus einer Zahl im Test.
const ordner = resolve(import.meta.dirname, '../../ingest/wzb/560-wortreste');
const url = pathToFileURL(resolve(ordner, 'pruefseite-560-wortreste.html')).href;

async function csvFaelle() {
  const roh = (await readFile(resolve(ordner, 'faelle.csv'), 'utf8')).replace(/^﻿/, '');
  const zeilen = roh.split('\n').filter(z => z.length > 0);
  const kopf = zeilen[0].split(';');
  // id, form und gruppe stehen vorn und tragen kein Semikolon
  expect(kopf.slice(0, 3)).toEqual(['id', 'form', 'gruppe']);
  return zeilen.slice(1).map(z => { const [id, form, gruppe] = z.split(';'); return { id, form, gruppe }; });
}

test.beforeEach(async ({ page }) => {
  await page.goto(url);
  await page.evaluate(() => localStorage.clear());
  await page.reload();
});

async function exported(page) {
  const wait = page.waitForEvent('download');
  await page.locator('#export-json').click();
  const d = await wait;
  return JSON.parse(await readFile(await d.path(), 'utf8'));
}

test('Fallzahl und Gruppen stimmen mit faelle.csv, alle unbearbeitet, kein Rückwärtsstrich', async ({ page }) => {
  const faelle = await csvFaelle();
  expect(faelle.length).toBeGreaterThan(0);
  await expect(page.locator('article.fall')).toHaveCount(faelle.length);
  const start = await exported(page);
  expect(start.format).toBe('mhdbdb-pruefseite');
  expect(start.kennung).toBe('mhdbdb-560-wzb-wortreste');
  expect(start.antworten.map(a => a.id).sort()).toEqual(faelle.map(f => f.id).sort());
  expect(start.antworten.every(a => a.stand === 'unbearbeitet' && !a.antwort)).toBe(true);
  // ein KI-Vorschlag steht genau an den Karten der Gruppe A, und er ist keine Antwort
  const mitVorschlag = start.antworten.filter(a => a.vorschlag).map(a => a.id).sort();
  expect(mitVorschlag).toEqual(faelle.filter(f => f.gruppe === 'A').map(f => f.id).sort());
  expect(start.antworten.filter(a => a.vorschlag).every(a => a.vorschlag.startsWith('KI-Vorschlag (Regel E, '))).toBe(true);
  // jede Karte zeigt einen Beleg mit sichtbarem Zeilenwechsel
  await expect(page.locator('article.fall .beleg')).toHaveCount(faelle.length);
  expect((await page.locator('article.fall .zitat').allInnerTexts()).every(t => t.includes('↵'))).toBe(true);
  // die Seite trägt je Form so viele Karten wie die CSV
  for (const form of new Set(faelle.map(f => f.form))) {
    const soll = faelle.filter(f => f.form === form).length;
    const ist = await page.locator('article.fall .fall-kopf h3 .form', { hasText: new RegExp('^' + form + '\\s') }).count();
    expect(ist, 'Karten für ' + form).toBe(soll);
  }
  expect(await page.locator('body').innerText()).not.toContain('`');
});

test('Keine Antwortoption nennt als Partner ein Token ohne Buchstaben', async ({ page }) => {
  const werte = await page.locator('article.fall input[type=radio]').evaluateAll(
    els => els.map(e => e.value));
  const verbinden = werte.filter(w => w.startsWith('Verbinden'));
  expect(verbinden.length).toBeGreaterThan(0);
  // einzige Verbinden-Option ohne Partner: die Gruppe A bietet ein anderes Lemma für denselben Nachbarn an
  const OHNE_PARTNER = 'Verbinden, aber anderes Lemma (in die freie Antwort)';
  for (const w of verbinden.filter(w => w !== OHNE_PARTNER)) {
    // Form "Verbinden mit dem Token davor (x), ..." oder "... nächsten Wort danach (x, hinter y), ...":
    // der Partner steht als erstes in der Klammer, vor einem Komma
    const m = w.match(/\(([^,)]*)/);
    if (m) expect(m[1], 'Partner in: ' + w).toMatch(/\p{L}/u);
    // Form "Verbinden mit x zu y, ...": der Partner steht zwischen "mit" und "zu"
    const z = w.match(/^Verbinden mit (.+?) zu /);
    if (z) expect(z[1], 'Partner in: ' + w).toMatch(/\p{L}/u);
    // jede andere Verbinden-Option nennt einen Partner in einer dieser beiden Formen
    expect(m || z, 'kein Partner erkennbar in: ' + w).toBeTruthy();
  }
  // Option und Hinweiszeile der Karte nennen dasselbe Wort ("Wort davor: x," im Hinweis)
  let geprueft = 0;
  for (const karte of await page.locator('article.fall').all()) {
    const hinweis = await karte.locator('.beleg-mehr').innerText();
    const optionen = await karte.locator('input[type=radio]').evaluateAll(els => els.map(e => e.value));
    for (const o of optionen) {
      const p = o.match(/^Verbinden mit dem (?:Token|nächsten Wort) (davor|danach) \(([^,)]+)/);
      if (!p) continue;
      geprueft += 1;
      expect(hinweis, 'Hinweis nennt nicht das Wort der Option: ' + o).toContain('Wort ' + p[1] + ': ' + p[2] + ',');
    }
  }
  expect(geprueft).toBeGreaterThan(0);
  // Was die Karte in Winkelklammern als Nachbarteil markiert, trägt einen Buchstaben
  const zitate = await page.locator('article.fall .zitat').allInnerTexts();
  const markiert = zitate.flatMap(t => [...t.matchAll(/‹([^›]*)›/g)].map(x => x[1]));
  expect(markiert.length).toBeGreaterThan(0);
  for (const m of markiert) expect(m, 'markiertes Token ohne Buchstaben').toMatch(/\p{L}/u);
  // mindestens eine Karte hat den Ersatz "nächstes Wort hinter dem Satzzeichen" bekommen
  expect(verbinden.some(w => w.includes('nächsten Wort'))).toBe(true);
});

test('Antwort, Kommentar und Stand überleben Neuladen; Export und Import laufen rund', async ({ page }) => {
  await page.locator('#name').fill('Testperson');
  const karte = page.locator('article.fall').first();
  await karte.locator('input[type=radio]').nth(2).check();
  await karte.locator('textarea.komm').fill('Kommentar mit äöü');
  await karte.locator('.stand-wahl button[data-stand="offen"]').click();
  const gespeichert = await exported(page);
  const a0 = gespeichert.antworten[0];
  expect(a0.stand).toBe('offen');
  expect(a0.antwort).toBeTruthy();
  expect(a0.kommentar).toBe('Kommentar mit äöü');
  expect(gespeichert.bearbeiterin).toBe('Testperson');

  // Speichern ist entprellt (350 ms): erst neu laden, wenn der Browser es hat
  await expect.poll(() => page.evaluate(() => Object.keys(localStorage)
    .some(k => (localStorage.getItem(k) || '').includes('Kommentar mit')))).toBe(true);
  await page.reload();
  expect((await exported(page)).antworten).toEqual(gespeichert.antworten);

  await page.evaluate(() => localStorage.clear());
  await page.reload();
  page.on('dialog', d => d.accept());
  await page.locator('#import').setInputFiles({
    name: 'export.json', mimeType: 'application/json',
    buffer: Buffer.from(JSON.stringify(gespeichert)),
  });
  const zurueck = await exported(page);
  expect(zurueck.antworten[0]).toMatchObject({ stand: 'offen', kommentar: 'Kommentar mit äöü', antwort: a0.antwort });
});

test('Import einer fremden Prüfseite wird abgelehnt', async ({ page }) => {
  let meldung = '';
  page.on('dialog', async d => { meldung = d.message(); await d.accept(); });
  await page.locator('#import').setInputFiles({
    name: 'fremd.json', mimeType: 'application/json',
    buffer: Buffer.from(JSON.stringify({ format: 'mhdbdb-pruefseite', kennung: 'anderes', antworten: [] })),
  });
  await expect.poll(() => meldung).toContain('anderen Prüfseite');
  expect((await exported(page)).antworten.every(a => a.stand === 'unbearbeitet')).toBe(true);
});
