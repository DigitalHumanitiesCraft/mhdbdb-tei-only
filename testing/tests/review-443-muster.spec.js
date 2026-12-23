import { test, expect } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
import { resolvePython, pythonEnv } from '../../scripts/python-bin.js';

// Musterseite des Prüfseiten-Formats (#443). Der erste Test hält sie gegen scripts/review/review_page.py,
// die übrigen prüfen damit die Vorlage selbst und nicht eine archivierte Kopie.
const wurzel = resolve(import.meta.dirname, '../..');
const url = pathToFileURL(resolve(wurzel, 'examples/review-pages/443-muster.html')).href;
const KENNUNG = 'pruefseite:mhdbdb-443-muster';

test.beforeEach(async ({ page }) => {
  // Zählt die Töne, statt sie zu spielen
  await page.addInitScript(() => {
    window.__toene = 0;
    const param = { setValueAtTime() {}, exponentialRampToValueAtTime() {} };
    window.AudioContext = class {
      constructor() { this.currentTime = 0; this.state = 'running'; this.destination = {}; }
      createOscillator() { return { frequency: {}, connect() {}, start() { window.__toene += 1; }, stop() {} }; }
      createGain() { return { gain: param, connect() {} }; }
    };
  });
  await page.goto(url);
});

const karte = (page, id) => page.locator('#fall-' + id);
const toene = page => page.evaluate(() => window.__toene);
async function datei(page, klick) {
  const wait = page.waitForEvent('download');
  await page.locator(klick).click();
  return readFile(await (await wait).path(), 'utf8');
}
async function einlesen(page, name, mimeType, inhalt) {
  let meldung = '';
  page.once('dialog', async d => { meldung = d.message(); await d.accept(); });
  await page.locator('#import').setInputFiles({ name, mimeType, buffer: Buffer.from(inhalt) });
  await expect.poll(() => meldung).not.toBe('');
  return meldung;
}

test('Die eingecheckte Musterseite passt zur Vorlage', () => {
  const aus = execFileSync(resolvePython(), [resolve(wurzel, 'scripts/review/build-443-muster.py'), '--pruefen'],
    { encoding: 'utf-8', env: pythonEnv() });
  expect(aus).toContain('passt zur Vorlage');
});

test('Dunkel ist voreingestellt, eine alte Einstellung zählt nicht, die gewählte bleibt', async ({ page }) => {
  const html = page.locator('html');
  await expect(html).toHaveAttribute('data-theme', 'dark');
  // Fassung 1.0.0 schrieb ":thema" bei jedem Öffnen, ohne dass jemand gewählt hat
  await page.evaluate(k => localStorage.setItem(k + ':thema', 'light'), KENNUNG);
  await page.reload();
  await expect(html).toHaveAttribute('data-theme', 'dark');
  await page.locator('#thema').click();
  await expect(html).toHaveAttribute('data-theme', 'light');
  await page.reload();
  await expect(html).toHaveAttribute('data-theme', 'light');
});

test('Gedruckt wird hell, auch aus der dunklen Ansicht', async ({ page }) => {
  const farbe = () => page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  expect(await farbe()).toBe('rgb(15, 23, 42)');
  await page.emulateMedia({ media: 'print' });
  expect(await farbe()).toBe('rgb(255, 255, 255)');
});

test('Der Ton kommt beim Abhaken, nicht beim Umentscheiden, und lässt sich abschalten', async ({ page }) => {
  const k = karte(page, 'jaget');
  await k.locator('input[type=radio]').first().check();
  const einKlang = await toene(page);
  expect(einKlang).toBeGreaterThan(0);
  await k.locator('input[type=radio]').nth(1).check();
  await k.locator('button[data-stand="offen"]').click();
  await k.locator('button[data-stand="unbearbeitet"]').click();
  expect(await toene(page)).toBe(einKlang);
  await karte(page, 'oren').locator('button[data-stand="offen"]').click();
  expect(await toene(page)).toBe(2 * einKlang);

  await page.locator('#ton').click();
  await expect(page.locator('#ton')).toHaveAttribute('aria-pressed', 'false');
  await page.reload();
  await expect(page.locator('#ton')).toHaveAttribute('aria-pressed', 'false');
  await karte(page, 'gebeine').locator('input[type=radio]').first().check();
  expect(await toene(page)).toBe(0);
});

test('Eine Eingabe ohne Stand fällt auf der Karte auf, und der Export fragt nach', async ({ page }) => {
  await page.locator('#name').fill('Testperson');
  const k = karte(page, 'oren');
  await k.locator('textarea.komm').fill('nur ein Kommentar');
  await expect(k.locator('.statusmark')).toContainText('Eingabe ohne Stand');
  await expect(page.locator('#fortschritt-text')).toContainText('Eingabe ohne Stand: 1');

  // Die Karte ist weggefiltert; der Link in der Rückfrage holt sie zurück
  await page.locator('.chip[data-filter="entschieden"]').click();
  await expect(k).toBeHidden();
  await page.locator('#export-json').click();
  await expect(page.locator('#rueckfrage')).toBeVisible();
  await expect(page.locator('#rueckfrage-name')).toBeHidden();
  await page.locator('#rueckfrage-faelle a').click();
  await expect(k).toBeVisible();
  // und stellt sie unter die Leiste, nicht dahinter
  const unterLeiste = () => page.evaluate(() => document.querySelector('#fall-oren').getBoundingClientRect().top
    - document.querySelector('.bar').getBoundingClientRect().bottom);
  await expect.poll(unterLeiste).toBeLessThan(30);
  expect(await unterLeiste()).toBeGreaterThanOrEqual(0);

  const roh = JSON.parse(await datei(page, '#rueckfrage-weiter'));
  const a = roh.antworten.find(x => x.id === 'oren');
  expect(a).toMatchObject({ stand: 'unbearbeitet', eingabeOhneStand: true, kommentar: 'nur ein Kommentar' });
  await expect(page.locator('#rueckfrage')).toBeHidden();

  await k.locator('button[data-stand="entschieden"]').click();
  await expect(k.locator('.statusmark')).toHaveText('entschieden');
  const fertig = JSON.parse(await datei(page, '#export-json'));
  expect(fertig.antworten.every(x => x.eingabeOhneStand === false)).toBe(true);
});

test('Ohne Namen fragt der Export nach, mit Namen nicht', async ({ page }) => {
  await page.locator('#export-html').click();
  await expect(page.locator('#rueckfrage-name')).toBeVisible();
  await expect(page.locator('#rueckfrage-stand')).toBeHidden();
  await expect(page.locator('#name')).toBeFocused();
  await page.locator('#name').fill('Testperson');
  expect(await datei(page, '#export-html')).toContain('Testperson');
  await expect(page.locator('#rueckfrage')).toBeHidden();
});

test('Bericht und JSON tragen dieselben Daten, und beide lassen sich einlesen', async ({ page }) => {
  const boese = 'ein </script> & "Zitat" \\u003c äöü';
  await page.locator('#name').fill('Testperson');
  await karte(page, 'jaget').locator('input[type=radio]').nth(1).check();
  await karte(page, 'jaget').locator('textarea.komm').fill(boese);
  const json = JSON.parse(await datei(page, '#export-json'));
  const bericht = await datei(page, '#export-html');

  const leser = await page.context().newPage();
  await leser.setContent(bericht);
  const drin = JSON.parse(await leser.locator('#pruefdaten').textContent());
  expect(drin.antworten).toEqual(json.antworten);
  expect(drin.antworten[0].kommentar).toBe(boese);
  await expect(leser.locator('article').first()).toContainText(boese);
  // im Bericht läuft kein Skript, und der Datenstand zeigt keine rohe Entität
  expect(await leser.locator('script:not([type="application/json"])').count()).toBe(0);
  expect(await leser.locator('body').innerText()).not.toContain('&middot;');
  await leser.close();

  for (const [name, typ, inhalt] of [['b.html', 'text/html', bericht], ['e.json', 'application/json', JSON.stringify(json)]]) {
    await page.evaluate(() => localStorage.clear());
    await page.reload();
    await expect(karte(page, 'jaget').locator('.statusmark')).toHaveText('unbearbeitet');
    expect(await einlesen(page, name, typ, inhalt)).toContain('Eingelesen: 1 bearbeiteter Fall');
    expect(JSON.parse(await datei(page, '#export-json')).antworten).toEqual(json.antworten);
    expect(await toene(page)).toBe(0);
  }
});

test('Nach einem Import zählt, was danach eingetragen wird', async ({ page }) => {
  await page.locator('#name').fill('Testperson');
  await karte(page, 'jaget').locator('input[type=radio]').first().check();
  await karte(page, 'jaget').locator('textarea.komm').fill('aus der Datei');
  const export1 = await datei(page, '#export-json');
  // Dieser Fall steht nur im Browser, nicht in der Datei: der Import ersetzt ihn
  await karte(page, 'gebeine').locator('input[type=radio]').first().check();
  expect(await einlesen(page, 'e.json', 'application/json', export1)).toContain('ersetzt');
  await expect(karte(page, 'gebeine').locator('.statusmark')).toHaveText('unbearbeitet');

  await karte(page, 'jaget').locator('textarea.komm').fill('danach geändert');
  await karte(page, 'oren').locator('input[type=radio]').nth(1).check();
  await expect(karte(page, 'oren').locator('.statusmark')).toHaveText('entschieden');
  const pruefe = async () => {
    const a = JSON.parse(await datei(page, '#export-json')).antworten;
    expect(a.map(x => [x.id, x.stand, x.kommentar])).toEqual([
      ['jaget', 'entschieden', 'danach geändert'], ['gebeine', 'unbearbeitet', ''], ['oren', 'entschieden', '']]);
  };
  await pruefe();
  // Gespeichert wird verzögert: erst neu laden, wenn auch die letzte Antwort im Speicher steht
  await expect.poll(() => page.evaluate(k => JSON.parse(localStorage.getItem(k)).faelle.oren.stand, KENNUNG)).toBe('entschieden');
  await page.reload();
  await pruefe();
});

test('Eine fremde Datei wird abgelehnt, die Eingaben bleiben', async ({ page }) => {
  await page.locator('#name').fill('Testperson');
  await karte(page, 'jaget').locator('input[type=radio]').first().check();
  expect(await einlesen(page, 'x.html', 'text/html', '<html><body>kein Bericht</body></html>')).toContain('weder');
  expect(await einlesen(page, 'y.json', 'application/json',
    JSON.stringify({ format: 'mhdbdb-pruefseite', kennung: 'andere', antworten: [] }))).toContain('anderen Prüfseite');
  expect(JSON.parse(await datei(page, '#export-json')).antworten[0].stand).toBe('entschieden');
});
