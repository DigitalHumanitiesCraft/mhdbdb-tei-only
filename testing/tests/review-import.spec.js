import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

// Die sieben Prüfseiten aus Fassung 1.0.0 der Vorlage. Dort ging nach einem Import jede weitere
// Eingabe still verloren; der Fehler ist in den Seiten selbst behoben, ohne sie neu zu bauen.
const seiten = [
  'ingest/cor/phase3/pruefseite-139-m11.html',
  'ingest/pos-disambig/27-golden-set/pruefseite-golden-200.html',
  'ingest/pos-disambig/526-breve-wn/pruefseite-526.html',
  'ingest/review/359-borek/359-pruefseite.html',
  'ingest/wzb/370-corresp/pruefseite-370.html',
  'ingest/wzb/370-corresp/pruefseite-560-abc.html',
  'ingest/wzb/560-wortreste/pruefseite-560-wortreste.html',
];

async function exportiere(page) {
  const wait = page.waitForEvent('download');
  await page.locator('#export-json').click();
  return JSON.parse(await readFile(await (await wait).path(), 'utf8'));
}

for (const seite of seiten) {
  test(`Nach einem Import zählen weitere Eingaben: ${seite.split('/').pop()}`, async ({ page }) => {
    await page.goto(pathToFileURL(resolve(import.meta.dirname, '../..', seite)).href);
    await page.locator('#name').fill('Testperson');
    const ids = await page.locator('.fall').evaluateAll(els => els.slice(0, 2).map(e => e.id));
    const [a, b] = ids.map(id => page.locator(`[id="${id}"]`));
    await a.locator('textarea.komm').fill('vor dem Import');
    await a.locator('button[data-stand="offen"]').click();
    const datei = await exportiere(page);

    let meldung = '';
    page.once('dialog', async d => { meldung = d.message(); await d.accept(); });
    await page.locator('#import').setInputFiles({
      name: 'e.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(datei)),
    });
    await expect.poll(() => meldung).toContain('Eingelesen: 1');

    await a.locator('textarea.komm').fill('nach dem Import');
    await b.locator('button[data-stand="entschieden"]').click();
    await expect(b.locator('.statusmark')).toHaveText('entschieden');
    const pruefe = async () => {
      const antworten = (await exportiere(page)).antworten;
      const von = id => antworten.find(x => 'fall-' + x.id === id);
      expect(von(ids[0])).toMatchObject({ stand: 'offen', kommentar: 'nach dem Import' });
      expect(von(ids[1])).toMatchObject({ stand: 'entschieden' });
    };
    await pruefe();
    // Gespeichert wird verzögert: erst neu laden, wenn die letzte Eingabe im Speicher steht
    await expect.poll(() => page.evaluate(id => Object.keys(localStorage).filter(k => k.startsWith('pruefseite:'))
      .some(k => { try { return JSON.parse(localStorage.getItem(k)).faelle[id].stand === 'entschieden'; } catch { return false; } }),
    ids[1].slice('fall-'.length))).toBe(true);
    await page.reload();
    await pruefe();
  });
}
