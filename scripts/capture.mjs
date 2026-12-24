import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {chromium} from '@playwright/test';

const base = process.env.NEXUSGRAPH_WEB_URL || 'http://127.0.0.1:8766/';
const output = 'docs/screenshots';
const media = 'docs/demo';
await mkdir(output,{recursive:true});
await mkdir(media,{recursive:true});
const browser = await chromium.launch({channel:'chrome',headless:true});
const page = await browser.newPage({viewport:{width:1440,height:900},reducedMotion:'reduce'});
const views = ['explorer','reasoning','temporal','extraction','corpus','retrieval','evaluation'];
const browserErrors = [];
page.on('pageerror',error=>browserErrors.push(error.message));
const waitPaint = () => page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
async function shot(name) {
  await page.evaluate(() => window.scrollTo(0,0));
  await waitPaint();
  await page.screenshot({path:output + '/' + name + '.png',animations:'disabled'});
}
try {
  for (const route of views) {
    await page.goto(base + '#' + route);
    await page.locator('h1').waitFor();
    await shot(route);
  }
  await page.getByRole('button',{name:/Who owns Beacon Gateway during the disputed period/}).click();
  await page.getByText('conflict',{exact:true}).first().waitFor();
  await shot('conflict');
  await page.getByLabel('Known on',{exact:true}).fill('2025-08-20');
  await page.getByText('retracted',{exact:true}).first().waitFor();
  await shot('correction');
  await page.getByRole('link',{name:'Reasoning Desk'}).click();
  await page.getByRole('button',{name:'View path on graph'}).click();
  await page.locator('.graph-overlay').getByText('3 entities · 2 relationships').waitFor();
  await shot('path');

  const viewport = [];
  for (const [width,height] of [[1920,1080],[1440,900],[1280,720],[1024,768],[390,844]]) {
    await page.setViewportSize({width,height});
    await page.goto(base + '#explorer');
    await page.reload();
    await page.locator('#stage').waitFor();
    await shot('explorer-' + width);
    viewport.push(await page.evaluate(() => ({
      width:innerWidth,height:innerHeight,document_width:document.documentElement.scrollWidth,
      graph_width:document.querySelector('#stage').clientWidth,
    })));
  }
  await page.setViewportSize({width:1440,height:900});
  await page.getByRole('button',{name:'Zoom in'}).focus();
  const frames = await page.evaluate(async () => {
    const elapsed = [];
    const control = document.querySelector('[data-camera=in]');
    for(let i=0;i<30;i++){
      const start = performance.now();
      control.click();
      await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
      elapsed.push(performance.now()-start);
      document.querySelector('[data-camera=reset]').click();
    }
    return elapsed;
  });
  await writeFile('evidence/chrome-capture.json', JSON.stringify({
    browser:browser.version(), viewport, page_errors:browserErrors,
    zoom_two_frame_proxy_ms:frames,
    accessibility_limit:'Automated scans and keyboard checks do not establish screen-reader behavior.',
  },null,2) + '\n');

  const benchmark = JSON.parse(await readFile('evidence/hotpot-retrieval.json','utf8')).summary;
  const titleFor = {
    bm25:'BM25',dense:'Dense',hybrid:'Lexical + dense',iterative:'Iterative text',
    graph:'Graph traversal','graph-hybrid':'Graph + text','graph-no-rank':'Graph without ranking',
  };
  const bars = Object.entries(benchmark.methods).map(([method,row]) =>
    '<div class="bar"><strong>'+titleFor[method]+'</strong><div><i style="width:'+100*row.complete+'%"></i></div><b>'+
    (100*row.complete).toFixed(1)+'%</b></div>').join('');
  await page.setContent('<!doctype html><html lang="en"><meta charset="UTF-8"><title>Evidence completeness</title><style>' +
    'body{font-family:Segoe UI,Arial,sans-serif;background:#edf2eb;color:#182b21;display:grid;place-items:center;min-height:100vh;margin:0}' +
    'main{background:white;width:min(780px,90vw);padding:38px 45px;border:1px solid #cdd9ce;border-radius:10px}' +
    'h1{font-size:36px;letter-spacing:-1.4px;margin:0 0 6px}p{margin:0 0 26px;color:#42594d}.bar{display:grid;grid-template-columns:200px 1fr 65px;gap:14px;align-items:center;margin:12px 0}' +
    '.bar div{height:17px;background:#e6eee6;border-radius:3px}.bar i{display:block;height:17px;background:#3e7c61;border-radius:3px}.bar b{text-align:right}</style>' +
    '<main><h1>Complete evidence-chain retrieval</h1><p>HotpotQA distractor validation · '+benchmark.n+
    ' held-out questions · At most eight sentences per question</p>'+bars+'</main></html>');
  await page.locator('main').screenshot({path:output+'/retrieval-chart.png',animations:'disabled'});
  const fixture = JSON.parse(await readFile('evidence/meridian.json','utf8'));
  const percentage = value => (value * 100).toFixed(1) + '%';
  const screenshot = async route => 'data:image/png;base64,' + (await readFile(output + '/' + route + '.png')).toString('base64');
  const slides = [
    ['NexusGraph', 'Temporal knowledge and evidence retrieval',
      'Explore documented relationships, compare dates and trace claims to source passages.',
      'explorer'],
    ['A provenance-first graph', 'Document → version → span → assertion',
      'SQLite preserves immutable source versions and reviewed entity decisions. Bounded traversal returns original supporting passages.',
      'extraction'],
    ['Two clocks, one claim', 'Valid on vs. known on',
      'Backdated corrections can resolve disputed ownership while leaving the prior snapshot available for inspection.',
      'conflict'],
    ['Graph retrieval results', 'HotpotQA · ' + benchmark.n + ' held-out questions',
      'Complete evidence chain: graph + text ' + percentage(benchmark.methods['graph-hybrid'].complete) +
      ' · iterative text ' + percentage(benchmark.methods.iterative.complete) +
      ' · lexical + dense ' + percentage(benchmark.methods.hybrid.complete) + '.',
      'evaluation'],
    ['Reproduce and inspect', 'Local engine and saved workbench',
      fixture.temporal.filter(row=>row.passed).length + ' frozen fictional temporal checks passed. Run the local API, rebuild the export, and inspect per-case benchmark evidence.',
      'reasoning'],
  ];
  const sections = await Promise.all(slides.map(async ([title,subtitle,body,route]) =>
    '<section><div><div class="kicker">NEXUSGRAPH / TECHNICAL BRIEFING</div><h1>' + title + '</h1><h2>' +
    subtitle + '</h2><p>' + body + '</p></div><img src="' + await screenshot(route) + '" alt="Actual ' + route + ' capture"></section>'));
  await page.setContent('<!doctype html><html lang="en"><meta charset="UTF-8"><title>NexusGraph briefing</title><style>' +
    '@page{size:13.333in 7.5in;margin:0}*{box-sizing:border-box}body{margin:0;color:#173126;font-family:Segoe UI,Arial,sans-serif}' +
    'section{height:7.5in;display:grid;grid-template-columns:34% 66%;align-items:center;padding:42px;background:#eff3ed;break-after:page;gap:12px}' +
    'section:last-child{break-after:auto}h1{font-size:50px;line-height:.99;margin:16px 0;letter-spacing:-2.8px}h2{font-size:21px;line-height:1.15}' +
    'p{font-size:18px;line-height:1.4;color:#465f51;max-width:350px}.kicker{font:700 11px Consolas;color:#305d48;letter-spacing:1px}' +
    'img{display:block;width:100%;border:1px solid #a6b9a8;border-radius:10px;box-shadow:0 8px 20px #17312620}</style><body>' +
    sections.join('') + '</body></html>');
  await page.pdf({path:media+'/briefing.pdf',preferCSSPageSize:true,printBackground:true,tagged:true});
} finally {
  await browser.close();
}
