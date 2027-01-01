import { withGeminiBrowser, openGeminiPage } from '/home/julian/.claude/skills/gemini-chat/scripts/lib/gemini_client.mjs';
await withGeminiBrowser({ profileArg: undefined, headless: true }, async ({ page }) => {
  await openGeminiPage(page, 'https://gemini.google.com/app/5cdf88656faf0cc5');
  await page.waitForTimeout(5000);
  const btns = await page.evaluate(() => [...document.querySelectorAll('button')].map((b) => ({
    cls: b.className, aria: b.getAttribute('aria-label'), txt: (b.innerText||'').slice(0,30),
    disabled: b.disabled, vis: !!(b.offsetWidth||b.offsetHeight),
    box: (() => { const r=b.getBoundingClientRect(); return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]; })(),
  })).filter(b => b.vis));
  console.log(JSON.stringify(btns.slice(-25), null, 1));
  const inputs = await page.evaluate(() => [...document.querySelectorAll('input,textarea,[contenteditable]')].map(el => ({
    tag: el.tagName, type: el.getAttribute('type'), cls: el.className, ce: el.getAttribute('contenteditable'),
    aria: el.getAttribute('aria-label'),
    box: (() => { const r=el.getBoundingClientRect(); return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]; })(),
  })));
  console.log(JSON.stringify(inputs, null, 1));
});
