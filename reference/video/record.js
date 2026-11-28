// Records the whole demo as one WebM: provisioning four nodes from nothing, then Rohan's consent, withdrawal, erasure and offline verification.
// Prerequisites: video/server.py running (port 8300), Google Chrome, `npm i playwright`. Run: node record.js
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const OUT = path.join(__dirname, 'out'); fs.mkdirSync(OUT, { recursive: true });
const STAGE = 'http://127.0.0.1:8300/';
const EMAIL = { 8101: 'admin@nidhicm.example.in', 8102: 'admin@kavericm.example.in', 8103: 'admin@deccan.example.in', 8104: 'admin@crm.deccan.example.in' };
const CAP = `(() => { const mk = () => { if (document.getElementById('demo-cap')) return; const d = document.createElement('div'); d.id = 'demo-cap';
  d.style.cssText = 'position:fixed;left:0;right:0;bottom:0;z-index:2147483647;background:rgba(15,23,42,.95);color:#fff;font:600 18px/1.4 system-ui,sans-serif;padding:14px 26px;border-top:3px solid #38bdf8;pointer-events:none;min-height:78px;display:flex;align-items:center';
  d.innerHTML = '<span id="demo-step" style="color:#38bdf8;margin-right:16px;white-space:nowrap"></span><span id="demo-text"></span>'; document.documentElement.appendChild(d);
  const t = sessionStorage.getItem('demo-cap'); if (t) { const j = JSON.parse(t); document.getElementById('demo-step').textContent = j[0]; document.getElementById('demo-text').textContent = j[1]; } };
  document.addEventListener('DOMContentLoaded', mk); if (document.readyState !== 'loading') mk(); })();`;
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', args: ['--no-sandbox'] });
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 810 }, recordVideo: { dir: OUT, size: { width: 1440, height: 810 } } });
  await ctx.addInitScript(CAP);
  const page = await ctx.newPage();
  const sleep = ms => page.waitForTimeout(ms);
  const say = async (step, text, ms = 4000) => {
    await page.evaluate(([s, t]) => { sessionStorage.setItem('demo-cap', JSON.stringify([s, t])); const a = document.getElementById('demo-step'), b = document.getElementById('demo-text'); if (a) { a.textContent = s; b.textContent = t; } }, [step, text]);
    await sleep(ms);
  };
  const api = (p) => page.evaluate(async (u) => (await fetch(u)).json(), STAGE.replace(/\/$/, '') + p);
  const run = async (cmd) => {                       // start a command on the server and wait for it to finish
    await api('/api/run?cmd=' + cmd); await sleep(600);
    for (let i = 0; i < 600; i++) { const r = await page.evaluate(async () => (await (await fetch('/api/out?since=999999')).json()).running); if (!r) return; await sleep(500); }
  };
  const stage = async () => { await page.goto(STAGE, { waitUntil: 'load' }); await sleep(900); };
  const consoleAt = async (port, pages) => {
    await page.goto(`http://localhost:${port}/index.html`, { waitUntil: 'networkidle' }); await sleep(700);
    if (await page.locator('#email').count()) { await page.fill('#email', EMAIL[port]); await page.fill('#password', 'Passw0rd!x');
      await Promise.all([page.waitForURL(/dashboard/, { timeout: 20000 }), page.click('#loginBtn')]); await sleep(1800); }
    for (const [pg, step, text, ms] of pages) { if (pg) { await page.goto(`http://localhost:${port}/${pg}`, { waitUntil: 'networkidle' }); await sleep(1200); } await say(step, text, ms); }
  };

  await stage(); await api('/api/clear');
  await say('Intro', "Rohan's consent across four DX Nodes. We start from nothing: no nodes, no databases. Then we follow one consent from request to erasure.", 7000);
  await say('Intro', 'This is a test-mode run with synthetic data. It shows interoperable behaviour. It does not certify compliance with the Act or Rules.', 6000);

  await say('1  Start clean', 'Four nodes will play four roles: Nidhi (Rohan\'s Consent Manager), Kaveri (the hotel\'s Consent Manager), Deccan (the hotel, the Data Fiduciary) and its CRM (the Data Processor). All four run TSI DX Node, the reference implementation, each branded for its participant.', 1500);
  await run('reset');
  await say('2  Start the nodes', 'Each node is one container with its own database.', 500); await run('up');
  await say('2  Start the nodes', 'Four nodes are up. None of them trusts anyone yet.', 3500);

  await say('3  One role per node', 'Each node is given one role at first set-up. The role is stored and a database trigger refuses any later change.', 500); await run('setup');
  await consoleAt(8101, [[null, '3  One role per node', 'The Nidhi Node console: Rohan\'s Consent Manager, role CM, with its own administrator. The red banner marks test mode. No registry has been loaded, so it trusts nobody.', 6500]]);
  await consoleAt(8103, [[null, '3  One role per node', 'The Deccan Node console: the hotel, role DF. A Consent Manager node can never host a data contract or carry personal data; the role lock enforces it.', 6000]]);
  await stage();

  await say('4  Identity', 'Each node makes its own transport key and certificate. The registry will list the public key.', 500); await run('identity');
  await say('5  The signed registry', 'One signed registry lists all four nodes: role, public keys, status. The profile says which services each role offers.', 500); await run('registry');
  await consoleAt(8103, [['partners.html', '5  The signed registry', 'The hotel did not negotiate with anyone. Its partners come only from the signed registry, read-only.', 6500],
    ['contracts.html', '5  The signed registry', 'The channels were created by the node itself from the registry and the profile. No invitations, no handshakes. A new Consent Manager would appear here with no change at the hotel.', 8000]]);
  await stage();

  await say('6  Data contract', 'The processor writes the data contract: the receiver decides which fields it accepts and which are masked or hashed.', 500); await run('data');
  await consoleAt(8104, [['contracts.html', '6  Data contract', 'hotel-guest-data was authored by the CRM. The hotel accepted it. Email will be hashed and phone masked on the wire.', 7000]]);
  await stage(); await say('7  Applications', 'Each party runs an application that talks only to its own node.', 500); await run('apps'); await run('start_apps');
  await say('7  Applications', 'Four applications are running. The boxes show what each party holds. Nothing is held yet.', 4500);

  await say('8  Rohan checks in', 'Rohan gives his handle at the hotel desk. The hotel keeps his details and asks its own Consent Manager, Kaveri, for consent.', 500); await run('checkin');
  await sleep(2500);
  await say('8  Rohan checks in', 'Kaveri finds Rohan\'s Consent Manager, Nidhi, through the registry, and relays the request. Neither Consent Manager sees his name, phone or email.', 5500);
  await page.evaluate(() => window.phone(true)); await say('9  Rohan decides', 'On his own Consent Manager\'s app, Rohan says yes to check-in verification and no to marketing.', 5500);
  await page.evaluate(() => document.getElementById('pbtn').classList.add('w')); await sleep(900);
  await run('decide'); await page.evaluate(() => window.phone(false));
  await say('9  Rohan decides', 'Nidhi signed a consent record (a PCA) and a GRANTED event. They came back through Kaveri, which added its own signed relay statement. The hotel verified all three and kept only an artefact id and an opaque token.', 9000);
  await say('9  Rohan decides', 'The hotel then sent his contact details to its CRM, tied to that consent. The contract the CRM wrote keeps the name, hashes the email and masks the phone.', 7000);
  await consoleAt(8103, [['transfers.html', '9  What the node recorded', 'On the hotel\'s node: the consent delivery arrived from Kaveri, and the data transfer to the CRM was delivered. Every hop is an audited transfer.', 7500],
    ['audit.html', '9  What the node recorded', 'The audit trail shows each call with a trace id, on both ends.', 5000]]);
  await stage();

  await say('10  Rohan withdraws', 'Later, Rohan withdraws. Nidhi signs a WITHDRAWN event and sends an erasure directive through Kaveri to the hotel.', 500); await run('withdraw');
  await say('10  Rohan withdraws', 'The hotel stopped processing, purged his name, email, phone and ID reference, kept the invoice under a named legal hold, and told the CRM.', 7500);
  await say('10  Rohan withdraws', 'The CRM deleted its copy and signed an acknowledgement. The hotel signed a receipt that says what was purged, what is kept by law, and who confirmed. It travelled back through Kaveri to Rohan\'s Consent Manager.', 9000);

  await say('11  Is there proof?', 'Now the question that matters: did the change reach everyone, and can anyone check? We take the signed records and verify them offline with the specification\'s verifier. No node is contacted.', 500); await run('verify');
  await say('11  Is there proof?', 'Signatures, event chain, relay statements, receipt and the processor\'s acknowledgement all verify. The records come from four independent nodes.', 8000);
  await say('Summary', 'Consent moved through two Consent Managers, a fiduciary and a processor on real nodes. Roles were fixed, trust came from one signed registry, and the evidence verifies offline.', 8000);
  await say('Limits', 'This proves interoperable behaviour in a test setup. It does not prove data was physically erased, and it is not a certification of compliance.', 7000);

  await ctx.close(); const v = fs.readdirSync(OUT).filter(f => f.endsWith('.webm')).map(f => ({ f, t: fs.statSync(path.join(OUT, f)).mtimeMs })).sort((a, b) => b.t - a.t)[0];
  fs.copyFileSync(path.join(OUT, v.f), path.join(__dirname, '..', 'dpdp-four-node-demo.webm')); console.log('video:', path.join(__dirname, '..', 'dpdp-four-node-demo.webm')); await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
