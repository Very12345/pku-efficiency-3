const { chromium } = require(process.env.REVIEW_PLAYWRIGHT_MODULE || 'playwright');
const { pathToFileURL } = require('node:url');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const root = __dirname;
const python = process.env.REVIEW_PYTHON || 'python';
const generator = path.join(root, 'build-review-html.py');
const publicPath = 'https://github.com/Very12345/pku-efficiency-3/blob/3d74351dc99a3dad334e1f2d9ad178b0a795c28c/review-supplements/2026-12-03/';
const jobs = [
  ['review-supplement.pdf', ''],
  ['101181-apparatus-route/supplement-101181.pdf', '1-12'],
  ['97973-paper-to-ppt/supplement-97973.pdf', '13-24'],
  ['97977-schematic/supplement-97977.pdf', '25-36'],
];
(async () => {
  execFileSync(python, [generator], {stdio: 'inherit'});
  const browser = await chromium.launch({headless: true, executablePath: process.env.REVIEW_CHROME_EXE});
  try {
    const page = await browser.newPage({viewport:{width:794,height:1122}});
    await page.goto(pathToFileURL(path.join(root,'review-document.html')).href);
    await page.emulateMedia({media:'print'});
    const layout=await page.evaluate(async (base)=>{
      await document.fonts.ready;
      await Promise.all([...document.images].map(img=>img.decode()));
      for (const a of document.querySelectorAll('a[href]')) {
        const target=a.getAttribute('href');
        if (!/^[a-z]+:/i.test(target) && !target.startsWith('#')) a.href=new URL(target,base).href;
      }
      return [...document.querySelectorAll('.sheet')].map(sheet=>{
        const rect=sheet.getBoundingClientRect(), content=sheet.querySelector('.content'), footer=sheet.querySelector('footer');
        return {
          title:content.querySelector('h1').innerText,
          sheetHeight:Math.round(rect.height),
          roomBelowContent:Math.round(footer.getBoundingClientRect().top-content.getBoundingClientRect().bottom),
          footRoom:Math.round(rect.bottom-footer.getBoundingClientRect().bottom),
          horizontalOverflow:sheet.scrollWidth>sheet.clientWidth+1
        };
      });
    },publicPath);
    if(layout.length!==36 || layout.some(row=>row.roomBelowContent<7||row.footRoom<25||row.horizontalOverflow)) {
      throw Error('Page layout failed: '+JSON.stringify(layout));
    }
    for(const [file,pageRanges] of jobs){
      await page.pdf({path:path.join(root,file),format:'A4',printBackground:true,preferCSSPageSize:true,pageRanges});
    }
    execFileSync(python, [generator, '--bookmark-pdfs'], {stdio: 'inherit'});
    console.log(JSON.stringify(layout));
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode=1; });
