// opens the upload folder like a phone would: title, PLAY, first start place; prints errors and megabytes
const { chromium } = require('playwright'); (async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); const [W, H] = process.argv[2] === 'l' ? [844, 390] : [390, 844];
  const c = await b.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 1, hasTouch: true, isMobile: true }), p = await c.newPage(), err = []; p.on('pageerror', (e) => err.push('E ' + e.message.slice(0, 200))); p.on('console', (m) => { if (m.type() === 'error') err.push('C ' + m.text().slice(0, 200)); });
  const t0 = Date.now(), T = () => ((Date.now() - t0) / 1000).toFixed(1); await p.addInitScript(() => { window.__Q = 'tier=low&fq=128&s=.4'; }); await p.goto('http://127.0.0.1:8125/'); await p.waitForFunction(() => window.__ready, null, { timeout: 110000 }); console.log('ready', T(), JSON.stringify(await p.evaluate(() => window.__t)));
  const stat = async (w) => console.log(w, T(), await (await fetch('http://127.0.0.1:8125/_stat')).text()); await stat('title'); await p.waitForTimeout(1500); await p.screenshot({ path: 'pt_title.jpg', type: 'jpeg', quality: 88 });
  await p.click('.go'); await p.waitForTimeout(1800); await p.screenshot({ path: 'pt_where.jpg', type: 'jpeg', quality: 88 }); await stat('where'); console.log(err.join('\n') || 'no errors'); await b.close();
})().catch((e) => { console.log('FAIL', e.message.slice(0, 300)); process.exit(1); });
