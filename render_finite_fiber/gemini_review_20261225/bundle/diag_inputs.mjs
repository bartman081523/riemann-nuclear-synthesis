import { withGeminiBrowser, openGeminiPage } from '/home/julian/.claude/skills/gemini-chat/scripts/lib/gemini_client.mjs';
await withGeminiBrowser({ profileArg: undefined, headless: true }, async ({ page }) => {
  await openGeminiPage(page, 'https://gemini.google.com/app/5cdf88656faf0cc5');
  await page.waitForTimeout(5000);
  const info = await page.evaluate(() => [...document.querySelectorAll('input[type="file"]')].map((el, i) => {
    const r = el.getBoundingClientRect();
    return { i, cls: el.className, accept: el.getAttribute('accept'), multiple: el.multiple, hidden: el.hidden,
      outer: el.outerHTML.slice(0, 400), parentCls: (el.parentElement?.className||'').slice(0,120),
      w: Math.round(r.width), h: Math.round(r.height) };
  }));
  console.log(JSON.stringify(info, null, 1));
});
