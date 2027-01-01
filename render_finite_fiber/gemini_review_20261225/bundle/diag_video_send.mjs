import { withGeminiBrowser, openGeminiPage } from '/home/julian/.claude/skills/gemini-chat/scripts/lib/gemini_client.mjs';
const f = '/run/media/julian/ML4/riemann/render_finite_fiber/gemini_review_20261225/clip_explainer_act1_0-25s.mp4';
await withGeminiBrowser({ profileArg: undefined, headless: true }, async ({ page }) => {
  await openGeminiPage(page, 'https://gemini.google.com/app/5cdf88656faf0cc5');
  await page.waitForTimeout(4000);
  const mediaInput = page.locator('input[type="file"][accept*="image/"]').first();
  await mediaInput.setInputFiles([f]);
  // wait for upload text
  for (let i=0;i<30;i++) {
    const done = await page.evaluate(() => /Das Video wurde hochgeladen/i.test(document.body.innerText||''));
    if (done) break;
    await page.waitForTimeout(1000);
  }
  const ed = page.locator('rich-textarea .ql-editor[contenteditable="true"], div.ql-editor[contenteditable="true"], [role="textbox"][contenteditable="true"]').first();
  await ed.click();
  await ed.fill('Test Video-Upload Bestätigung: bitte nenne in 1 Satz, was du im angehängten Clip siehst (Titel/Inhalt).');
  await page.waitForTimeout(800);
  const send = page.locator('button[aria-label*="Senden" i], button[aria-label*="Send" i]').first();
  console.log('send count:', await send.count(), 'disabled:', await send.isDisabled().catch(()=>'err'));
  const box = await send.boundingBox();
  console.log('send box:', JSON.stringify(box));
  await send.click();
  console.log('clicked, waiting...');
  for (let i=0;i<40;i++) {
    const st = await page.evaluate(() => ({uqs: document.querySelectorAll('user-query').length, mrs: document.querySelectorAll('model-response').length}));
    console.log(`i=${i}`, JSON.stringify(st));
    if (st.uqs > 10) break;
    await page.waitForTimeout(1000);
  }
  await page.waitForTimeout(2000);
  await page.screenshot({ path: 'diag_video_sent.png' });
});
