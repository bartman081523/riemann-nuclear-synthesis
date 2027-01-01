// Non-mutating diagnostic of the Gemini chat page (no click on send).
import { withGeminiBrowser, openGeminiPage } from '/home/julian/.claude/skills/gemini-chat/scripts/lib/gemini_client.mjs';

const chatUrl = 'https://gemini.google.com/app/5cdf88656faf0cc5';
const shot = '/run/media/julian/ML4/riemann/render_finite_fiber/gemini_review_20261225/bundle/diag_page.png';

await withGeminiBrowser({ profileArg: undefined, headless: true }, async ({ page }) => {
  try {
    await openGeminiPage(page, chatUrl);
    console.log('opened', page.url());
  } catch (e) {
    console.log('open failed:', e.message);
  }
  // wait some time for SPA turn hydration
  await page.waitForTimeout(6000);
  console.log('after 6s url:', page.url());
  console.log('title:', await page.title().catch(() => ''));
  const info = await page.evaluate(() => {
    const q = (s) => document.querySelectorAll(s).length;
    const ed = document.querySelector('rich-textarea .ql-editor[contenteditable="true"], div.ql-editor[contenteditable="true"], [role="textbox"][contenteditable="true"]');
    const send = document.querySelector('button.send-button, button[aria-label*="Senden" i], button[aria-label*="Send" i]');
    const dialogs = [...document.querySelectorAll('[role="dialog"], .mat-mdc-dialog-surface, .cdk-overlay-container')].length;
    const bodyTxt = (document.body?.innerText || '').slice(0, 1000);
    return {
      modelResponses: q('model-response'),
      userQueries: q('user-query'),
      editor: !!ed,
      editorDisplay: ed ? getComputedStyle(ed).display : null,
      editorBox: ed ? ed.getBoundingClientRect().toJSON() : null,
      sendBtn: send ? { disabled: send.disabled, aria: send.getAttribute('aria-label'), box: send.getBoundingClientRect().toJSON() } : null,
      dialogs,
      bodyTxt,
    };
  });
  console.log(JSON.stringify(info, null, 2));
  await page.screenshot({ path: shot, fullPage: false }).catch((e) => console.log('shot fail', e.message));
  console.log('screenshot written', shot);
}).catch((e) => { console.error('FATAL', e); process.exitCode = 1; });
