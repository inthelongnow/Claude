// usage: node render.js page.html out.pdf|- out.png|- [scale] [clipX clipY clipW clipH (css px)]
const { chromium } = require('playwright');
(async () => {
  const [,, html, pdf, png, scale, cx, cy, cw, ch] = process.argv;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 2616, height: 1752 }, deviceScaleFactor: Number(scale || 1) });
  await page.goto('file://' + html, { waitUntil: 'load' });
  await page.evaluate(async () => { await document.fonts.ready; });
  if (pdf && pdf !== '-') {
    await page.pdf({ path: pdf, width: '27.25in', height: '18.25in', printBackground: true,
      margin: { top: 0, right: 0, bottom: 0, left: 0 }, preferCSSPageSize: true });
  }
  if (png && png !== '-') {
    const opts = { path: png };
    if (cw) opts.clip = { x: Number(cx), y: Number(cy), width: Number(cw), height: Number(ch) };
    await page.screenshot(opts);
  }
  await browser.close();
})();
