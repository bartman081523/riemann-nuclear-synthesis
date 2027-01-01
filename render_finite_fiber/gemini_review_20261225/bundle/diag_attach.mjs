import { withGeminiBrowser, openGeminiPage } from '/home/julian/.claude/skills/gemini-chat/scripts/lib/gemini_client.mjs';
const file = '/run/media/julian/ML4/riemann/render_finite_fiber/gemini_review_20261225/bundle/all_scripts_overlays_and_srt.md';
await withGeminiBrowser({ profileArg: undefined, headless: true }, async ({ page }) => {
  await openGeminiPage(page, 'https://gemini.google.com/app/5cdf88656faf0cc5');
  // wait hydration
  for (let i=0;i<30;i++) { if (await page.locator('model-response').count() >= 10) break; await page.waitForTimeout(500); }
  console.log('modelResponses:', await page.locator('model-response').count());
  const fileInput = page.locator('input[type="file"].hidden-file-input, input[type="file"]').first();
  console.log('fileInput count:', await page.locator('input[type="file"].hidden-file-input, input[type="file"]').count());
  await fileInput.setInputFiles([file]);
  await page.waitForTimeout(2500);
  const ed = page.locator('rich-textarea .ql-editor[contenteditable="true"], div.ql-editor[contenteditable="true"], [role="textbox"][contenteditable="true"]').first();
  await ed.click();
  await ed.fill('Kurztest Platzhalter');
  await page.waitForTimeout(1500);
  const res = await page.evaluate(() => {
    const send = [...document.querySelectorAll('button')].find(b => /senden|send/i.test((b.getAttribute('aria-label')||'') + ' ' + b.className));
    const sels = ['button.send-button:not([disabled])','button[aria-label*="Senden" i]:not([disabled])','button[aria-label*="Send" i]:not([disabled])'].map(s => s + ' => ' + document.querySelectorAll(s).length);
    return {
      sels,
      send: send ? {cls: send.className, aria: send.getAttribute('aria-label'), disabled: send.disabled, box: send.getBoundingClientRect().toJSON()} : null,
      dialogs: document.querySelectorAll('[role="dialog"], .mat-mdc-dialog-surface, .cdk-overlay-container').length,
      filenames: (document.body.innerText.match(/all_scripts|overlays|\.md/gi)||[]).slice(0,10),
      bodyTail: document.body.innerText.slice(-1500),
    };
  });
  console.log(JSON.stringify(res, null, 1));
  await page.screenshot({ path: 'diag_attach.png' });
});
