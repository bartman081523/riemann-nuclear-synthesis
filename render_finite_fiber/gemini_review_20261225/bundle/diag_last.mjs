import { withGeminiBrowser, openGeminiPage } from '/home/julian/.claude/skills/gemini-chat/scripts/lib/gemini_client.mjs';
await withGeminiBrowser({ profileArg: undefined, headless: true }, async ({ page }) => {
  await openGeminiPage(page, 'https://gemini.google.com/app/5cdf88656faf0cc5');
  for (let i=0;i<40;i++) { if (await page.locator('model-response').count() >= 10) break; await page.waitForTimeout(500); }
  await page.waitForTimeout(2500);
  const uq = page.locator('user-query');
  const mr = page.locator('model-response');
  const n = await uq.count();
  console.log('uq count:', n, 'mr count:', await mr.count());
  for (let i = Math.max(0, n - 2); i < n; i++) {
    const ufull = await uq.nth(i).innerText().catch(()=> '');
    const mfull = i < await mr.count() ? await mr.nth(i).innerText().catch(()=> '') : '';
    console.log(`\n===== idx ${i} USER (${ufull.length} chars) =====\n` + ufull.slice(0, 1200));
    console.log(`\n===== idx ${i} MODEL (${mfull.length} chars) =====\n` + mfull.slice(0, 1200));
    // list attachment chips inside user-query
    const chips = await uq.nth(i).locator('img, [class*="attachment"], [class*="file"], a[href*="usercontent"], [class*="card"]').evaluateAll(els => els.slice(0,30).map(e => ({tag:e.tagName, alt:e.getAttribute('alt'), txt:(e.innerText||'').slice(0,50), cls:(e.className||'').toString().slice(0,120)}))).catch(()=>[]);
    console.log('chips:', JSON.stringify(chips).slice(0,1000));
  }
});
