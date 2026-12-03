// Render an HTML file to an A4 PDF with page numbers, using Playwright's Chromium.
const path = require('path');
const { chromium } = require('playwright');
(async () => {
  const [, , inHtml, outPdf] = process.argv;
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto('file://' + path.resolve(inHtml), { waitUntil: 'load' });
  await page.pdf({
    path: outPdf, format: 'A4', printBackground: true, displayHeaderFooter: true,
    headerTemplate: '<div></div>',
    footerTemplate: '<div style="width:100%;font-size:8px;color:#888;padding:0 14mm;display:flex;justify-content:space-between;font-family:sans-serif"><span>SIEM for SOC Analysts: Splunk · Elastic · Sentinel</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>',
    margin: { top: '14mm', bottom: '16mm', left: '13mm', right: '13mm' },
  });
  await browser.close();
})();
