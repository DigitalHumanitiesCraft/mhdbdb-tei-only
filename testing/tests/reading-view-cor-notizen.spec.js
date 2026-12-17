/**
 * Editorische Notizen der CoReMA-Bücher (#139) stehen im TEI, aber nicht im Lesetext:
 * <note type="editorial-de"> und <note type="editorial-en"> sind Anmerkungen der Quelle in
 * nhd. und englischer Prosa, zum Teil mitten im Satz. Derselbe Grundsatz wie bei den
 * Weingrüßen (reading-view-bre-notizen.spec.js). COR_BS1 trägt sie vor einem Rezept,
 * COR_M11 eine im Satz vor "vnd halt sie veber daz fiuer".
 */
import { test, expect } from '@playwright/test';

async function lesetext(page, textId, wort) {
    await page.goto(`/korpus.html?search=salz&textId=${textId}`);
    await page.waitForSelector('#loadingScreen', { state: 'hidden', timeout: 30000 });
    await expect(page.locator('#readingBody')).toContainText(wort, { timeout: 30000 });
    return (await page.locator('#readingBody').textContent()).replace(/\s+/g, ' ');
}

test('Lesetext von COR_BS1 zeigt keine editorischen Notizen, aber das Rezept', async ({ page }) => {
    const text = await lesetext(page, 'COR_BS1', 'sulcz');
    expect(text).toContain('Ain sulcz von fuessen mach also');
    expect(text).not.toContain('Wahrscheinlich Sulz aus Schwein');
    expect(text).not.toContain('Probably aspic');
});

test('Lesetext von COR_M11 zeigt keine englische Notiz im Satz', async ({ page }) => {
    const text = await lesetext(page, 'COR_M11', 'koestelin');
    expect(text).toContain('vnd halt sie veber daz fiuer');
    expect(text).not.toContain('Unclear if relation');
    expect(text).not.toContain('joke recipe');
});
