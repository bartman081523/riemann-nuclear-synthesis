import { withGeminiBrowser, openGeminiPage } from '/home/julian/.claude/skills/gemini-chat/scripts/lib/gemini_client.mjs';
await withGeminiBrowser({ profileArg: undefined, headless: true }, async ({ page }) => {
  await openGeminiPage(page, 'https://gemini.google.com/app/5cdf88656faf0cc5');
  for (let i=0;i<40;i++) { if (await page.locator('model-response').count() >= 10) break; await page.waitForTimeout(500); }
  await page.waitForTimeout(2000);
  const uq = page.locator('user-query');
  const mr = page.locator('model-response');
  console.log('counts uq/mr:', await uq.count(), await mr.count());
  for (let i = Math.max(0, await uq.count()-3); i < await uq.count(); i++) {
    const ut = (await uq.nth(i).innerText().catch(()=> '')).replace(/\n/g,' ').slice(0,200);
    let mt = '';
    if (i < await mr.count()) mt = (await mr.nth(i).innerText().catch(()=> '')).replace(/\n/g,' ').slice(0,240);
    console.log(`--- idx ${i}\nUSER: ${ut}\nMODEL: ${mt}`);
  }
});
