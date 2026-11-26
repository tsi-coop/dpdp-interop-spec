// Records the real Simulator UI on the guided path: silent, captions burned into the page.
//   python3 simulator/serve.py     then     NODE_PATH=<dir with playwright> node videos/record_industry_video.js
const { chromium } = require("playwright"); const fs = require("fs"), path = require("path");
const OUT = path.join(__dirname, "dpdp-simulator-hospital-guided.webm"); const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, recordVideo: { dir: __dirname, size: { width: 1440, height: 900 } } });
  const p = await ctx.newPage(); await p.goto("http://127.0.0.1:8700/"); await p.addStyleTag({ content: "body{padding-bottom:90px}" });
  const cap = async (t, ms) => { await p.evaluate(t => { let d = document.getElementById("cap"); if (!d) { d = document.createElement("div"); d.id = "cap"; d.style.cssText = "position:fixed;left:0;right:0;bottom:0;padding:14px 40px;background:rgba(10,18,32,.94);color:#fff;font:600 20px system-ui;text-align:center;z-index:99;min-height:64px"; document.body.appendChild(d) } d.textContent = t }, t); await sleep(ms ?? Math.max(2800, t.length * 62)) };
  const top = () => p.evaluate(() => window.scrollTo(0, 0));
  const tab = async k => { await p.click(`#rtabs button[data-k="${k}"]`); await sleep(1800) };
  const idle = async () => p.waitForFunction(() => /Next: step|Finished/.test(document.getElementById("next")?.textContent || ""), null, { timeout: 60000 });

  await cap("Consent Manager interoperability for DPDP: a simulator you can use, not just watch.", 3500);
  await cap("Real parties run on this machine: two Consent Managers, a hospital, processors and a registry. Synthetic data only.", 4500);
  await p.evaluate(() => window.scrollTo(0, 700)); await cap("Pick a scenario: core protocol, extension packs, or an industry: hospital, lender, school, e-commerce, voice.", 4500); await top();
  await p.click('.pcard[data-id="S30"]'); await sleep(600);
  await cap("The brief: who is involved, what each party may hold, and the journey ahead.", 5000);
  await p.click("#begin"); await p.waitForSelector("#next:not([disabled])", { timeout: 40000 }); await cap("Real parties are running. We step through; nothing runs until we say so.", 3500);
  await p.click("#next"); await p.waitForSelector(".req.mine", { timeout: 30000 }); await sleep(800);
  await cap("Step 1. The hospital asks Priya for treatment (required) and research (optional). The scenario waits for her.", 5500);
  await cap("She decides on her phone: here she agrees to both. These are real clicks.", 4000);
  await p.click(".req.mine .ap"); await idle(); await sleep(1500);
  await cap("The signed consent now exists. Its purposes name a HEALTH_RECORD category as a label; no health data is in it.", 5500);
  await tab("desk");
  await cap("The hospital's desk: what it may do is decided from the consent it holds. Research was granted, so it is allowed.", 5500);
  await p.click('.ra[data-c="RESEARCH_EXPORT"]'); await sleep(2200); await cap("Allowed: the data goes to the processor under the research purpose.", 4000);
  await tab("phone"); await cap("Priya's rights are on her phone. She files a grievance about her record.", 4000);
  await p.click('.rg[data-t="grievance"]'); await sleep(2500);
  await tab("desk"); await cap("The hospital works on it...", 2500); await p.click('.rs[data-s="IN_PROGRESS"]'); await sleep(2500);
  await tab("phone"); await sleep(800); await cap("...and Priya follows it on her own app: RECEIVED, then IN_PROGRESS. Each status is a signed, chained record.", 5500);
  await p.click("#next"); await p.waitForSelector(".req.mine", { timeout: 30000 }); await sleep(800);
  await cap("Step 2. The scenario now waits for Priya to withdraw.", 3500);
  await p.click(".req.mine .wd"); await idle(); await sleep(1200);
  await cap("The hospital stops, erases what it may, and reports what it must keep.", 4000);
  await tab("desk"); await p.click('.ra[data-c="RESEARCH_EXPORT"]'); await sleep(2200);
  await cap("The same research activity is now BLOCKED: the consent is withdrawn. The principal's choice changed what the hospital can do.", 6500);
  await p.evaluate(() => document.querySelector("#steps").scrollIntoView({ block: "start" })); await cap("Every check passed, each tied to a requirement id: the clinical record is kept under a hold, and the receipt says so.", 6000); await top();
  await p.click("#vnow"); await sleep(3000);
  await cap("Verify: the offline verifier checks every record the Consent Managers hold, using only the keys inside each bundle.", 6000);
  await p.click(".tam"); await sleep(1500); await cap("Tamper with one flag and verification fails, naming the broken rules.", 5000);
  await cap("From here: start another scenario, or explore this same world. Its state is deleted when a new scenario begins.", 5000);
  await cap("This tool demonstrates interoperable behaviour with synthetic data. It does not certify compliance with the DPDP Act or Rules.", 5000);
  const v = p.video(); await ctx.close(); await b.close(); fs.renameSync(await v.path(), OUT); console.log(OUT);
})();
