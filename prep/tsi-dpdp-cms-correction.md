# tsi-dpdp-cms: terminology corrections

Based on `main` at commit `908e437` (21 Nov 2026) and the System Design PDF in `docs/design/`. Line numbers are from that commit.

**Code changes: none.** All edits are text: docs, comments and two visible strings. No API paths, `_func` names, fields, class names, file names or database objects change.

## Why

The CMS uses "Consent Manager" (CM) for its own platform, including a fiduciary running it for itself. In the DPDP Rules, a Consent Manager is a separate, registered intermediary that acts for the Data Principal and must avoid conflicts with Data Fiduciaries. The same word for both is misleading. The fix is vocabulary only.

## Vocabulary

| Use | Means |
|---|---|
| **CMS** | This software, in either mode |
| **Single mode** | A fiduciary runs the CMS for itself |
| **Aggregator mode** | A platform provider runs the CMS as a service for several fiduciaries, each an isolated tenant |
| **Platform provider** | The party running aggregator mode. Do not call it "operator": the CMS already uses "operator" for console users (OPERATOR role, DPO / Operator) |
| **Consent Manager** | Only the registered intermediary of the Act and Rules. Never the CMS |

Drop "Consent Aggregator". It is not a term in the Act or Rules.

## Edits

### 1. `README.md`

Line 8. Replace
`- **Consent Managers**, who can deploy the solution in multi-tenant mode to manage consent on behalf of one or more data fiduciaries`
with
`- **Platform providers**, who can deploy the solution in multi-tenant (aggregator) mode to offer consent management as a service to one or more data fiduciaries, each as an isolated tenant`

Add after the list, before "See Section 1…":
`**Terminology.** In this project, *CMS* means this consent management platform. A *Consent Manager* in the sense of the DPDP Act and Rules is a separate, registered intermediary that acts for the Data Principal. Running this software, in single or aggregator mode, does not by itself make an organisation a registered Consent Manager. This is not legal advice.`

Line 39 (Post 2 link text, retitled). Replace
`[Standardized Erasure Interface for DPDP Consent Managers]`
with
`[Standardized Erasure Interface for DPDP Consent Management Systems]`

Line 41 (Post 3): no change.

### 2. `web/tour/consent-manager.js`

Line 2. ` * TSI DPDP Consent Manager` → ` * TSI DPDP CMS consent widget`
Line 341. `console.warn("Consent Manager: Waiting…` → `console.warn("CMS: Waiting…`
Do not rename the file.

### 3. `web/console/admin/apps.html`

Line 277. `Describing how the App will use the consent manager` → `Describing how the App will use the CMS`

### 4. `examples/integration/scripts/purge/purge-handler.sh`

Line 5. `# back into the consent manager via update_purge_status.` → `# back into the CMS via update_purge_status.`

### 5. `examples/integration/scripts/purge/PurgeHandler.java`

Line 25. ` * the consent manager via update_purge_status.` → ` * the CMS via update_purge_status.`

### 6. `src/org/tsicoop/dpdpcms/service/v1/App.java`

Line 23. ` * App class for managing interfacing with Consent Manager.` → ` * App class for managing Apps (processors and other integrations) that interface with the CMS.`

### 7. `tests/regression-test-cases.md`

Line 835. `### TC-XCUT-08: Multi-tenant / Aggregator (Consent Manager) mode` → `### TC-XCUT-08: Multi-tenant / aggregator mode`
Line 837. `Configure the system in Consent Manager mode per…` → `Configure the system in aggregator (multi-tenant) mode per…`
Leave the "Last Verified" line alone.

### 8. `RELEASE_NOTES.md`

Leave lines 147 and 151 (history). **No release-note entry.** The changes are cosmetic and not part of a release; the README Terminology paragraph explains them. Remove the "Unreleased" entry if you added it.

### 9. System Design PDF: edit the PDF directly

The only copy in the repo is the exported PDF (13 pages, made by headless Chrome). Edit it directly. Verify every page after editing: text edits can shift layout.

**Text** (page numbers are in the PDF footer; line numbers are from a text extract and may differ):

| # | Where | Current | Replace with |
|---|---|---|---|
| 1 | §1 table, Data Fiduciary row, Mode column (extract lines 41-43; the text wraps) | "Single mode: one fiduciary, the Data Fiduciary and Consent Manager are the same entity." | "Single mode: one fiduciary; the Data Fiduciary runs the CMS itself." |
| 2 | §1 table, second row, first column | "Consent Manager / Consent Aggregator" | "Platform provider (aggregator mode)" |
| 3 | §1 table, second row, positioning | "Deploys the CMS as a managed service that manages consent on behalf of one or more Data Fiduciaries, each as an isolated tenant with its own policies, API keys, operators and data." | "Deploys the CMS as a managed service providing consent management to one or more Data Fiduciaries, each as an isolated tenant with its own policies, API keys, operators and data." |
| 4 | Abbreviations table | "CM / CA  Consent Manager / Consent Aggregator (multi-tenant operator)." | "PP  Platform provider: runs the CMS in aggregator (multi-tenant) mode." |
| 5 | §3.1, paragraph under the Level 0 diagram | "The Data Fiduciary System (DFS) collects consent through the Consent Manager (CM) (1) before receiving data (2). The DFS validates consent with the CM (3) before sending data (4) to a Data Processor (DP). The DP processes and informs the CM (5). When the principal modifies or withdraws consent, the CM notifies the DFS and DP to limit or delete the data (6). The DPO produces a report for the Data Protection Board (7)." | The same text with "the Consent Manager (CM)" and "the CM" replaced by "the CMS" |
| 6 | §3.1, italic line under that paragraph (extract line 103) | "In single mode the DFS and CM are the same deploying entity: the interaction is an internal module boundary. In aggregator mode they are distinct parties, as drawn." | "In single mode the DFS and the CMS are run by the same organisation: the interaction is an internal module boundary. In aggregator mode the CMS is run by a platform provider, a separate party from the DFS, as drawn." |
| 7 | §3.2, diagram caption (extract line 115) | "The Consent Manager serves the Data Fiduciary front end through the CMS SDK and controls data through service adapters at the Data Fiduciary and Data Processors." | "The CMS serves the Data Fiduciary front end through the CMS SDK and controls data through service adapters at the Data Fiduciary and Data Processors." |
| 8 | §3.3, diagram caption (extract line 152) | "In single mode the DF and CM are the same organisation; in aggregator mode they are separate parties." | "In single mode the DF runs the CMS itself; in aggregator mode a platform provider runs it for the DF." |

Row 1 is the cell the extractor reported as "Consent Manager are the…" (line 42). It is the same sentence, not a new place.

**Diagrams** (check by eye):

| Diagram | Problem | Fix |
|---|---|---|
| §3.1 "Big Picture" / Level 0 | The central orange box is labelled "Consent Manager (CM)". It is an image, so it needs the image edited or the box covered and relabelled | "TSI DPDP CMS" (or "CMS") |
| §3.2 Architecture (conceptual) | The large container is titled "Consent Manager". Also an image | "TSI DPDP CMS" |
| §3.3 Data flow | Already says "TSI DPDP CMS" | None |

If a diagram has an exported source file, change the label there and re-export. Otherwise paint over the label in the PDF and retype it at the same size.

**Optional, same spirit:** the abbreviations table says "PCA: Portable Consent Artifact … (wallet concept)". If you want one spelling across your posts, use "Artefact". Not required for this change.

## Your plan

1. Make these edits locally on `main`, including the PDF.
2. Tell me the local path of the repo. I will review the uncommitted changes against `908e437`.
3. I check that: only comments, strings and docs changed; no "Consent Manager", "Consent Aggregator" or "on behalf of … fiduciaries" wording is left; API names are untouched; and the PDF text matches the table above.
4. You commit.

I will not run a build unless you ask. Whether aggregator-mode platform providers need registration depends on what they do. That is a legal question I cannot settle.

## Review of your local edits (23 Nov)

Reviewed `/home/tsi/opensource/tsi-dpdp-cms` working tree against `908e437`. All text edits and the eight PDF table edits match this note. One change from my side: rename the aggregator-mode party to **platform provider**, because "operator" already means a console user in the CMS (README, PDF §3.3 diagram, page 2 text, TC-XCUT-08). Five re-edits (the release-note entry is dropped): README line 8 and four PDF places (the §1 table row label, the abbreviation row, the §3.1 italic line, the §3.3 caption). The same section 9 table above now uses the new term.
