// Custom Gemini chat sender: attaches docs to the document input and
// images/videos to the media input (both native inputs on the Gemini page).
import fs from 'node:fs';
import path from 'node:path';
import { withGeminiBrowser, openGeminiPage } from '/home/julian/.claude/skills/gemini-chat/scripts/lib/gemini_client.mjs';

const args = process.argv.slice(2);
let chatId = '5cdf88656faf0cc5';
let messageFile = null;
let inlineMessage = null;
let timeoutSec = 300;
const docs = [];
const media = [];

for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '--chat') chatId = args[++i];
  else if (a === '--message-file') messageFile = args[++i];
  else if (a === '--message') inlineMessage = args[++i];
  else if (a === '--doc') docs.push(path.resolve(args[++i]));
  else if (a === '--media') media.push(path.resolve(args[++i]));
  else if (a === '--timeout') timeoutSec = Number(args[++i]);
}

if (!messageFile && !inlineMessage) { console.error('Missing --message-file or --message'); process.exit(1); }
const message = inlineMessage || fs.readFileSync(messageFile, 'utf8');
for (const f of [...docs, ...media]) {
  if (!fs.existsSync(f)) { console.error('Missing file', f); process.exit(1); }
}

const chatUrl = `https://gemini.google.com/app/${chatId}`;
console.log(`[${new Date().toISOString()}] opening ${chatUrl} | docs=${docs.length} media=${media.length}`);

await withGeminiBrowser({ profileArg: undefined, headless: true }, async ({ page }) => {
  await openGeminiPage(page, chatUrl);
  await page.waitForTimeout(3000);
  const initialUser = await page.evaluate(() => document.querySelectorAll('user-query').length);
  const initialModel = await page.evaluate(() => document.querySelectorAll('model-response').length);
  console.log(`[${new Date().toISOString()}] hydrated: userQueries=${initialUser} modelResponses=${initialModel}`);

  if (docs.length > 0) {
    const docInput = page.locator('input[type="file"].hidden-file-input').first();
    await docInput.setInputFiles(docs);
    console.log(`[${new Date().toISOString()}] attached docs: ${docs.map((f) => path.basename(f)).join(', ')}`);
    await page.waitForTimeout(1500);
  }
  if (media.length > 0) {
    const mediaInput = page.locator('input[type="file"][accept*="image/"]').first();
    await mediaInput.setInputFiles(media);
    console.log(`[${new Date().toISOString()}] attached media: ${media.map((f) => path.basename(f)).join(', ')}`);
    await page.waitForTimeout(1500);
  }

  // Wait a fixed, reliable window for uploads to finish
  {
    const waitMs = Number(process.env.UPLOAD_WAIT_MS || 8000);
    await page.waitForTimeout(waitMs);
  }

  const editor = page.locator('rich-textarea .ql-editor[contenteditable="true"], div.ql-editor[contenteditable="true"], [role="textbox"][contenteditable="true"]').first();
  await editor.click();
  await editor.fill(message);
  await page.waitForTimeout(500);
  console.log(`[${new Date().toISOString()}] filled prompt (${message.length} chars)`);

  const sendBtn = page.locator('button[aria-label*="Senden" i]:not([disabled]), button[aria-label*="Send" i]:not([disabled]), button.send-button:not([disabled])').first();
  await sendBtn.waitFor({ state: 'visible', timeout: 15000 });
  await sendBtn.click();
  console.log(`[${new Date().toISOString()}] clicked send`);

  const start = Date.now();
  let seenNewUser = false;
  let lastText = '';
  let stableSince = 0;
  let finalText = '';
  let tick = 0;
  let consentClicked = 0;

  while (Date.now() - start < timeoutSec * 1000) {
    if (consentClicked < 3) {
      const consentBtn = page.locator('button:has-text("Zustimmen"):visible, [role="dialog"] button:has-text("Zustimmen"):visible').first();
      if (await consentBtn.count() > 0) {
        await consentBtn.click().catch(() => {});
        consentClicked++;
        console.log(`[${new Date().toISOString()}] clicked consent dialog "Zustimmen" (#${consentClicked})`);
        await page.waitForTimeout(1500);
        // If the message still sits in the editor, press send again
        const stillText = await editor.innerText().catch(() => '');
        const sendAgain = page.locator('button[aria-label*="Senden" i]:not([disabled]), button[aria-label*="Send" i]:not([disabled])').first();
        if (stillText && stillText.trim().length > 0 && await sendAgain.count() > 0) {
          await sendAgain.click().catch(() => {});
          console.log(`[${new Date().toISOString()}] re-clicked send after consent`);
          await page.waitForTimeout(800);
        }
      }
    }
    const state = await page.evaluate(() => {
      const uqs = document.querySelectorAll('user-query').length;
      const mrs = document.querySelectorAll('model-response');
      const last = mrs[mrs.length - 1];
      const stop = document.querySelector('button[aria-label*="Antwort stoppen" i], button[aria-label*="Stop" i], button.stop-button');
      const stopVisible = !!(stop && (stop.offsetWidth || stop.offsetHeight));
      const copy = last ? last.querySelector('copy-button button, button[data-test-id="gem-copy-button"], button[aria-label*="Kopieren" i], button[aria-label*="Copy" i]') : null;
      return { uqs, mrs: mrs.length, stopVisible, hasCopy: !!copy, lastText: last ? (last.innerText || '') : '' };
    });
    if (state.uqs > initialUser) seenNewUser = true;
    if (++tick % 10 === 0) console.log(`[${new Date().toISOString()}] tick uqs=${state.uqs} mrs=${state.mrs} stop=${state.stopVisible} len=${state.lastText.length}`);
    if (seenNewUser && state.mrs > initialModel && !state.stopVisible && state.lastText && state.hasCopy) {
      if (state.lastText === lastText) {
        if (Date.now() - stableSince >= 1200) { finalText = state.lastText; break; }
      } else { lastText = state.lastText; stableSince = Date.now(); }
    } else if (state.lastText && state.lastText !== lastText) { lastText = state.lastText; stableSince = Date.now(); }
    await page.waitForTimeout(500);
  }

  if (!finalText && lastText) finalText = lastText;
  const outPath = path.resolve('/run/media/julian/ML4/riemann/render_finite_fiber/gemini_review_20261225/bundle/last_gemini_reply.txt');
  fs.writeFileSync(outPath, finalText, 'utf8');
  console.log(`[${new Date().toISOString()}] wrote reply to ${outPath} (${finalText.length} chars)`);
  console.log('===== RESPONSE PREVIEW =====');
  console.log(finalText.slice(0, 3000));
}).catch((e) => {
  console.error('ERROR', e.stack || e.message);
  process.exitCode = 1;
});
