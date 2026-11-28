const { chromium } = require('playwright'); const path = require('path');
(async () => {
  const b = await chromium.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', args: ['--no-sandbox', '--allow-file-access-from-files'] });
  const p = await b.newPage({ viewport: { width: 1440, height: 810 } });
  await p.goto('file://' + path.resolve('../dpdp-four-node-demo.webm')); await p.waitForTimeout(1500);
  const dur = await p.evaluate(() => new Promise(r => { const v = document.querySelector('video'); v.currentTime = 1e9; v.onseeked = () => r(v.duration); setTimeout(() => r(v.duration), 4000); }));
  console.log('duration', dur);
  const marks = process.argv.slice(2).map(Number);
  for (const t of marks) { await p.evaluate(t => new Promise(r => { const v = document.querySelector('video'); v.pause(); v.onseeked = () => r(); v.currentTime = t; setTimeout(r, 3000); }), t); await p.waitForTimeout(400); await p.screenshot({ path: `qa/t${t}.png` }); }
  await b.close();
})();
