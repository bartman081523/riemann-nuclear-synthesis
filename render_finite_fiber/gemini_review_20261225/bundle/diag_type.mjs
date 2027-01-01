import { withGeminiBrowser, openGeminiPage } from '/home/julian/.claude/skills/gemini-chat/scripts/lib/gemini_client.mjs';
await withGeminiBrowser({ profileArg: undefined, headless: true }, async ({ page }) => {
  await openGeminiPage(page, 'https://gemini.google.com/app/5cdf88656faf0cc5');
  await page.waitForTimeout(6000);
  const ed = page.locator('rich-textarea .ql-editor[contenteditable="true"], div.ql-editor[contenteditable="true"], [role="textbox"][contenteditable="true"]').first();
  console.log('editor count:', await page.locator('rich-textarea .ql-editor[contenteditable="true"], div.ql-editor[contenteditable="true"], [role="textbox"][contenteditable="true"]').count());
  await ed.click();
  await ed.fill('TEST DIAGNOSE TEXT');
  await page.waitForTimeout(1000);
  const res = await page.evaluate(() => {
    const all = [...document.querySelectorAll('button')].map(b => {
      const r = b.getBoundingClientRect();
      return {cls: b.className.slice(0,80), aria: b.getAttribute('aria-label'), disabled: b.disabled, txt: (b.innerText||'').slice(0,20), x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)};
    }).filter(b => b.y > 650 && b.y < 900 && b.w > 0);
    return {buttons: all, modelResponses: document.querySelectorAll('model-response').length};
  });
  console.log(JSON.stringify(res, null, 1));
  await page.screenshot({ path: 'diag_typed.png' });
});
