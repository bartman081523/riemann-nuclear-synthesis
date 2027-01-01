import { withGeminiBrowser, openGeminiPage } from '/home/julian/.claude/skills/gemini-chat/scripts/lib/gemini_client.mjs';
const f = '/run/media/julian/ML4/riemann/render_finite_fiber/gemini_review_20261225/clip_explainer_act1_0-25s.mp4';
await withGeminiBrowser({ profileArg: undefined, headless: true }, async ({ page }) => {
  await openGeminiPage(page, 'https://gemini.google.com/app/5cdf88656faf0cc5');
  await page.waitForTimeout(4000);
  console.log('before:', await page.evaluate(() => ({uqs: document.querySelectorAll('user-query').length, mrs: document.querySelectorAll('model-response').length})));
  const mediaInput = page.locator('input[type="file"][accept*="image/"]').first();
  await mediaInput.setInputFiles([f]);
  await page.waitForTimeout(3000);
  for (let i=0;i<24;i++) {
    const st = await page.evaluate(() => {
      const txt = document.body.innerText || '';
      const uploading = /Wird hochgeladen|Hochladen|Uploading|Verarbeitung|wird verarbeitet/i.test(txt);
      const previews = [...document.querySelectorAll('.file-preview-container, .new-file-preview-container, .query-file-preview, user-query-file-preview, [class*="video"], video')].map(e => (e.tagName+':'+((e.innerText||'').slice(0,60)))).slice(0,15);
      const ed = document.querySelector('rich-textarea .ql-editor[contenteditable="true"], div.ql-editor[contenteditable="true"], [role="textbox"][contenteditable="true"]');
      const send = [...document.querySelectorAll('button')].find(b => /senden|send/i.test(b.getAttribute('aria-label')||''));
      let tail = txt.slice(-400).replace(/\n+/g,' | ');
      return { uploading, previews, edText: ed ? (ed.innerText||'').slice(0,50) : null, sendDisabled: send ? send.disabled : null, sendAria: send ? send.getAttribute('aria-label') : null, tail };
    });
    console.log(`t=${i*2}s`, JSON.stringify(st));
    if (!st.uploading && st.previews.length) break;
    await page.waitForTimeout(2000);
  }
  await page.screenshot({ path: 'diag_video.png' });
});
