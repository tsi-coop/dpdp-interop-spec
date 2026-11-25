# Internal note: AA pricing and what it means for us (for knowledge, not for the whitepaper)

> **Status: internal thinking note. Not for the whitepaper, the spec or the README** (decision 2026-11-25). Purpose: be ready for the pricing questions that will come after the whitepaper is released. Written 2026-11-25. Figures are **press-reported** (Elets BFSI, 25 Nov 2026, https://bfsi.eletsonline.com/sahamati-account-aggregator-fees/, which quotes the Sahamati CEO speaking to Moneycontrol) and **not verified against a primary source**. All arithmetic is mine and illustrative. Nothing here is legal advice **[LEGAL-REVIEW]**. The public-facing counter-view is in `AA-lessons.md` (qualitative only, no figures).

## 1. The big question
Can AA stay affordable for small-ticket credit while paying banks for the data they share? It is a question about **who pays, for what, and how often**. Our network is a different kind of rail, but the question will be put to us as "who pays for this?".

## 2. What the press reports (recap; full detail in `PENDING-LOG.md` section H)
* Per successful data pull, the party using the data pays: 13-month bank statement about INR 8.64 to 9.60 per account before GST; about INR 23 to 34 including GST for a person with two or three accounts.
* Three components: an AA fee, a fee for the data provider (usually the bank), an ecosystem fee for Sahamati. No split published in the article.
* Effective 1 Dec 2026; review six months after launch (described as a committee that "may revise").
* Small-ticket lenders (loans of INR 10,000 to 50,000) say it squeezes margins; they screen "eight to ten applications" for each loan. The AA side says banks were never promised free data and bear delivery costs; AA data is used beyond lending.

## 3. Why the screening multiple matters (illustrative arithmetic)
The fee is paid on every applicant screened, but only the funded applicant produces revenue.

| | Low case | High case |
|---|---|---|
| Fee per applicant (2 or 3 accounts, incl. GST) | INR 23 | INR 34 |
| Applicants screened per loan | 8 | 10 |
| **Fee per funded loan** | **INR 184** | **INR 340** |
| As a share of a INR 10,000 loan | 1.8% | 3.4% |
| As a share of a INR 50,000 loan | 0.4% | 0.7% |

Assumptions: every screened applicant is fetched on all accounts for 13 months; no caching or re-use; nothing else is charged. Real behaviour will differ. The point is the shape: **cost scales with attempts, revenue with approvals**, and the ticket size sets the pain.

## 4. How our network differs, and where it does not

| Aspect | AA (as reported) | This proposal |
|---|---|---|
| What is carried | Data fetched from a provider | Consent, lifecycle and erasure evidence; the data leg is between fiduciary and processor, not through a CM |
| Who bears per-unit cost | The data provider delivers data, so a provider fee exists | No third party's data is being sold; no data-provider fee in the protocol |
| Verification | Typically through the AA | **Offline by design**: anyone verifies a signed record without calling a server, so there is nothing to meter |
| Per-event compute and storage | Not our concern | Negligible. Python, one core, about 800-byte payload: sign about 126 microseconds, verify about 312 microseconds; about 4.5 KB raw (about 6 KB signed) stored per consent. Re-measure on a production stack before using any number |
| What really costs money | Fetch delivery, platform | **Fixed costs:** 24x7 availability, key custody, principal-facing product, support, liability, seven-year retention, security review, certification **[LEGAL-REVIEW]** |
| Frequency | Every screening attempt | Consent is per fiduciary and purpose; withdrawal is rare. But a request is still made per applicant if the fiduciary asks each time |

**Reading.** Marginal cost per consent is near zero and fixed cost is high. A price per message would be arbitrary and would reproduce the screening-multiple problem. A flat or tiered fee per participant, sized to cover fixed cost, fits the cost structure better. That is a view for the market and the Board to test, not something the protocol should encode.

## 5. Where cost can come back in anyway
1. **Two CMs in the path.** CM-A and CM-B each do work. If each charges, the fiduciary or principal pays twice. This is the interchange-fee problem seen in payments. Our design keeps CM-B as a relay only, which argues for one side being paid and settlement between CMs being a bilateral matter outside the spec.
2. **Registry operation.** Someone must run it. Funding model undecided; short validity and signing have a running cost.
3. **Node operation by each participant.** Self-hosted means each pays its own infrastructure. A small processor or small lender may find that a burden. Hosted offerings would reduce it but raise the sub-contracting and hub concerns (`NODE-SOFTWARE-ANALYSIS.md`).
4. **Per-applicant consent requests.** If a lender asks for consent for every screened applicant, and a CM charges per request, we get AA's problem under another name. Mitigation lies in product design (consent re-use across a fiduciary's purposes, requesting consent only at a later funnel stage), not in the protocol.
5. **The principal.** Under Part B item 8 a CM acts in a fiduciary capacity towards the principal, and items 9 and 10 require it to avoid conflicts of interest with fiduciaries. A CM paid mainly by fiduciaries has an obvious tension. A principal-paid model is unlikely at scale. **[LEGAL-REVIEW]** I found no provision on CM charges in the Gazette text (text search only; check properly).

## 6. Funding models (for discussion, none proposed)

| Model | For | Against |
|---|---|---|
| Free at the point of use, funded by a regulator or an industry levy (UPI-like) | Lowest barrier; best for small-ticket credit | Sustainability for private CMs; who pays the levy |
| Per use, with a cap or ticket-size tiers (AA-like) | Matches use | Screening multiple; small-ticket pain; price-setting governance |
| Flat or tiered subscription per participant | Fits fixed-cost structure; predictable | Hurts the smallest participants unless tiered |
| Cross-subsidy (larger participants pay more) | Protects small-ticket users | Needs governance and a trusted allocator |

## 7. Likely questions after release, and a suggested line
Each line is conditional on this being our view, not a claim about AA or about what CMs will charge.

| Question | Suggested line |
|---|---|
| "Will this add a per-fetch style charge?" | The protocol carries consent and erasure evidence, not data fetches, and verification is offline. It sets no prices and must not depend on any commercial model. |
| "Who pays for it?" | Not decided here. Marginal cost is near zero; the costs are fixed (operation, key custody, retention). That points to participant-level, not per-message, pricing, but that is for the market and the Board. |
| "Is it free?" | Don't say yes. Say the protocol and tools are open source; running a node, a CM or the registry costs money. |
| "Will two CMs mean two fees?" | The relay CM only relays. How CMs settle with each other is outside the spec; we think a single-sided charge is the cleaner design. |
| "What about small lenders and small processors?" | Single-CM operation is the normal case; a processor's burden is one node and one adapter; a cost model will be published as illustration. |
| "What if a CM stops being paid or exits?" | Open item, top priority: signed records must stay verifiable and exportable. The protocol must never turn a payment lapse into a cliff for a principal's records. |
| "Isn't this just AA again?" | The lessons are why we start with discovery, channels and erasure. The cost lesson is why we keep pricing out of the protocol and publish cost drivers. |

**Do not say:** that it will be free; any price, per-message or otherwise; anything about what AA, Sahamati or any CM should charge; that the model "solves" small-ticket affordability; any statement on legality of CM fees.

## 8. What to do before release (suggested, not done)
1. Find the primary source for the AA rate card (Sahamati or RBI) and keep this note's figures as internal only.
2. Finish the benchmark script and re-measure on a production-grade stack (`PENDING-LOG.md` section F). Publish only as an illustration, labelled.
3. Add a simulator **cost meter** (messages, signatures, verifications, bytes per party and per hop) so we can answer "what does one consent cost" with a measured number for each scenario.
4. Prepare a one-page "cost drivers" explainer: fixed versus marginal, who bears what, what the protocol does not decide.
5. Check the Gazette text for anything on CM remuneration; settle the legal reading of the fiduciary duty and conflict-of-interest provisions in this context.
6. Decide the registry funding story (links to open question 1 in the whitepaper).

## 9. What I do not know
* The primary text of the rate card, its exact scope (which data types, what is chargeable) and the split between the three components.
* Whether the reported "eight to ten applications per loan" is typical or a lender's claim.
* What CMs under the DPDP Rules will charge, or whether the Board will regulate it.
* Whether our fixed-cost estimate holds at scale; only micro-benchmarks exist.
