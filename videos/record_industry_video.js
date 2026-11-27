// Records the real Simulator UI on the guided path: silent, captions burned into the page.
//   python3 simulator/serve.py     then     NODE_PATH=<dir with playwright> node videos/record_industry_video.js
const { chromium } = require("playwright"); const fs = require("fs"), path = require("path");
const OUT = path.join(__dirname, "dpdp-simulator-hospital-guided.webm"); const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, recordVideo: { dir: __dirname, size: { width: 1440, height: 900 } } });
  const p = await ctx.newPage(); await p.goto(process.env.SIM_URL || "http://127.0.0.1:8700/"); await p.addStyleTag({ content: "body{padding-bottom:90px}" });
  const cap = async (t, ms) => { await p.evaluate(t => { let d = document.getElementById("cap"); if (!d) { d = document.createElement("div"); d.id = "cap"; d.style.cssText = "position:fixed;left:0;right:0;bottom:0;padding:14px 40px;background:rgba(10,18,32,.94);color:#fff;font:600 20px system-ui;text-align:center;z-index:99;min-height:64px"; document.body.appendChild(d) } d.textContent = t }, t); await sleep(ms ?? Math.max(2800, t.length * 62)) };
  const top = () => p.evaluate(() => window.scrollTo(0, 0));
  const nextBtn = () => p.waitForSelector("#cnext:not([disabled])", { timeout: 60000 });
  const press = async (ms = 900) => { await nextBtn(); await p.click("#cnext"); await sleep(ms) };
  const scene = () => p.innerText("#scene h3").catch(() => "");
  const narr = () => p.innerText("#narr").catch(() => "");
  // press Next until the flow pane's title (or the narration) matches
  const until = async (re, max = 40) => { for (let i = 0; i < max; i++) { if (re.test(await scene()) || re.test(await narr())) return; await press(); } throw new Error("never reached " + re) };

  await cap("Consent Manager interoperability for DPDP: a simulator you can use, not just watch.", 3500);
  await cap("Real parties run on this machine: two Consent Managers, a hospital, processors and a registry. Synthetic data only.", 4500);
  await p.evaluate(() => window.scrollTo(0, 700)); await cap("Pick a scenario: core protocol, extension packs, or an industry: hospital, lender, school, e-commerce, voice.", 4500); await top();
  await p.click('.pcard[data-id="S30"]'); await sleep(600);
  await cap("The brief: who is involved, what each party may hold, and the journey ahead.", 5000);
  await p.click("#begin"); await sleep(1500); await cap("Real parties are running. The narration pane on the right drives everything: nothing moves until we press Next.", 4500);
  await press(6000); await cap("Step 1 opens with who is involved and the person's action. Next shows each message in turn.", 5000);
  await press(); await cap("The guest checks in at the hospital desk. The hospital then asks the patient's Consent Manager for consent, carrying the notice.", 6000);
  await until(/Principal's phone/i); await cap("Priya's phone: the hospital asks for treatment (required) and research (optional). She taps Accept; the Consent Manager signs her decision.", 7000);
  await until(/result/i); await cap("The step ends with what it proved, each check tied to a requirement id. No health data is in the consent.", 6000);
  await press(5000); await cap("Next step: the hospital's desk and Priya's rights, all in the same flow.", 4000);
  await until(/withdraw/i, 60); await cap("Priya withdraws. The hospital stops, erases what it may, and reports what it must keep under a hold.", 6000);
  for (let i = 0; i < 80; i++) { await nextBtn(); const t = await p.innerText("#cnext"); if (/Verify/.test(t)) break; await press(500) }
  await cap("The walk is over. Next becomes Verify the records.", 3500); await p.click("#cnext"); await sleep(2500);
  await cap("Verify uses the same two panes. It names the consent artefact it is checking and goes stage by stage.", 5500);
  for (let i = 0; i < 4; i++) { await p.click("#vnext"); await sleep(1800) } await cap("Each stage lists the real checks that ran and explains how it is verified.", 5500);
  for (let i = 0; i < 40; i++) { const t = await p.innerText("#narr"); if (/Tamper and see/.test(t)) break; await p.click("#vnext"); await sleep(1200) }
  await sleep(1800); await cap("Tamper with one flag, leave the signature alone: verification fails and names the broken rules.", 6000);
  await cap("From here: start another scenario, or explore this same world. Its state is deleted when a new scenario begins.", 5000);
  await cap("This tool demonstrates interoperable behaviour with synthetic data. It does not certify compliance with the DPDP Act or Rules.", 5000);
  const v = p.video(); await ctx.close(); await b.close(); fs.renameSync(await v.path(), OUT); console.log(OUT);
})();
