# Corrections for the three TSI TechAdvisory posts, and the pull-model question

> Working note, not normative. Drafted 2026-11-23 by comparing the three posts with the repo at the current commit. The posts were read from their public pages; the repo is the reference for "what the spec says now". Nothing here has had legal review. `[repo link]` placeholders need the final GitHub URL (see NOTES.md A.2).

## 1. One story for all four artefacts

Use the same four sentences everywhere (posts, README, video):

1. **Posts 1 and 2** were early proposals: a portable, signed consent artefact, and a standard erasure interface.
2. **Post 3** showed how consent and erasure flow between two Consent Managers, as an illustration.
3. **`dpdp-interop-spec`** consolidates them into one open draft: a federated model, signed artefacts and events, signed erasure receipts, schemas, a verifier and a runnable demo.
4. It is a **solution design approach, not legal advice**, has had no legal review, and **will be withdrawn in favour of official interoperability standards when they are released**.

### Shared vocabulary (use these words, no variants)
| Use | Not |
|---|---|
| Portable Consent **Artefact** (PCA) | Artifact |
| **federated** model | four-corner, hub |
| Consent Manager (CM); **Registered Intermediary** where the statutory role is meant | CMP, aggregator |
| CM-A (principal's CM), CM-B (the CM the fiduciary connects to, relay only) | "fiduciary's CM" without the relay caveat |
| opaque subject token | user id, uid |
| signed erasure **receipt**, processor **acknowledgement** | purge status, ledger |
| "proposal", "draft", "illustrative" | "standard", "the protocol" without "draft" |

## 2. Post 1: "Solving Consent Fatigue via Portable Consent Artifacts (PCA)" (25 Jan)

### What to correct
| In the post | Now | Action |
|---|---|---|
| Example `"sig": "RSA_SHA256_..."` | EdDSA or ES256 only; RS256 is rejected (spec 4.3 SIG-001, conformance vector `alg-rs256-rejected`) | **Fix the example.** |
| `"uid": "DP-7890-TSI"` (direct principal id) | `principal.handle` plus `opaque_subject_token` | **Fix the example.** Data-blind rule (PRI-002). |
| Flat JSON: `v`, `uid`, `fid`, `ts`, `consents{}`, `sync_url` | Signed JWS. Claims: `pca_version`, `artefact_id`, `iss`, `jti`, `iat`, `nbf`, `exp`, `principal`, `consent_manager`, `data_fiduciary`, `notice{notice_id, notice_sha256}`, `purposes[]`, `retention` | Replace the schema, or label it "early sketch" and link `examples/pca-payload.json`. |
| `consents: {purpose_x: true}` | `purposes[]` each with `purpose_code`, `description`, `data_categories`, `lawful_basis`, `granted` | Update. |
| Artefact carries lifecycle; wallet syncs via `sync_url` | The PCA is **immutable** and has no status. Grant, update and withdrawal are separate signed, hash-chained events (spec 4) | Update the description of "lifecycle". |
| "DPDP Wallet" held by the principal, QR download | **Keep the wallet idea.** Spec 4.5 (informative): a wallet is a client role that can live in a CM's app or **any consumer app**. It holds and verifies copies and shows consents. Giving, changing and withdrawing consent still go through the principal's **registered** CM, and the issuing CM (CM-A) stays the source of truth. No wallet API or QR hand-off is defined yet | Reword (see below). Keep the QR screenshot only if you label it as a possible hand-off. |
| "Artifacts" | "Artefact" | Fix spelling. |
| (nothing) | Notice hash binds the artefact to the exact notice shown | Optional: mention it, it is the main addition. |

### Copy-ready note for the top of the post
> **Update, [date].** This post described an early design. It has since been consolidated into the open draft [`dpdp-interop-spec`]([repo link]), a solution design approach (not legal advice, no legal review). There, the artefact is a **signed JWS** (EdDSA or ES256, not RSA), identifies the principal by a **handle and an opaque token** rather than a user ID, and is **immutable**: grant, update and withdrawal are separate signed, hash-chained events. The consent **wallet** can live in a Consent Manager's own app or in any consumer app: it holds signed artefacts that anyone can verify offline, while giving, changing or withdrawing consent still goes through the principal's registered Consent Manager. The JSON below is the original sketch and is superseded. When official interoperability standards are released, the draft will be withdrawn in favour of them.

## 3. Post 2: "Standardized Erasure Interface for DPDP Consent Managers" (15 Feb)

### What to correct
| In the post | Now | Action |
|---|---|---|
| Processors poll "the Consent Manager" (`purge-queue`, in tsi-dpdp-cms) | **Terminology only.** In tsi-dpdp-cms that is the fiduciary-side CMS, not a registered Consent Manager. The spec now supports **both** modes: push (`POST <processor_base>/erasure`, FAN-004) and pull (`GET <fiduciary_base>/processor/erasure/pending`, `POST .../ack`, FAN-006 to FAN-008). A Consent Manager never serves the queue | Say "the CMS" where the post says "the Consent Manager". Keep the pull description. |
| `user_id: "patient_rahul_99"` in the response | Only `opaque_subject_token` (a real user id fails the PII check, `ERR_PII_IN_PAYLOAD`) | **Fix the example.** |
| `deadline` per request | No deadlines: statutory SLAs are out of scope (spec 6.5 note) | Remove or mark as the CMS's own policy field. |
| `status: COMPLETED` + `evidence_hash` | Processor returns a **signed ack** (`dpdp-ack+jwt`: `processor_id`, `iss`, `erasure_request_id`, `artefact_id`, `deleted`, `iat`). Fiduciary signs a **receipt** with `COMPLETED_FULL`, `PARTIAL_WITH_LEGAL_HOLD` or `INCOMPLETE_PROCESSOR_UNCONFIRMED` | Update. |
| `action_required: HARD_PURGE`, `data_category: HEALTH_VITALS` | Not in the spec; categories are free-form codes. Receipt lists `purged_categories` and `retained_under_legal_hold` | Mark as CMS-specific. |
| RPC style `_func: "list_purge_requests"` | REST under `/dpdp/v1/...`, OpenAPI in `openapi/`, JSON Schemas in `schemas/` | Update. |
| "immutable compliance ledger" | Hash-chained signed receipts (RCP-003) | Reword. |
| Retention limit as a trigger | Spec trigger: `PRINCIPAL_WITHDRAWAL`. Retention expiry is not modelled | Mention as not yet in the spec. |
| (nothing on retention law) | Legal-hold separation (HLD-001/002); codes are illustrative and unverified | Optional. |

### Copy-ready note for the top of the post
> **Update, [date].** The interface below is what the open-source `tsi-dpdp-cms` supports today. The open draft [`dpdp-interop-spec`]([repo link]) (a solution design approach, not legal advice) generalises it: erasure is orchestrated by the **Data Fiduciary**, processors return **signed acknowledgements**, and the fiduciary returns a **signed erasure receipt** that separates what was deleted from what is kept under legal hold. The draft uses opaque subject tokens instead of user IDs and sets no deadlines. The JSON below is the original CMS interface and is not the draft's wire format. When official interoperability standards are released, the draft will be withdrawn in favour of them.

## 4. Post 3: "Visualising DPDP Consent Manager Interoperability" (20 Nov)

Mostly consistent. Corrections:
| In the post | Now | Action |
|---|---|---|
| Flow starts with the handle (step 1) | Flow starts with the **hotel's consent notice** (step 1), then the handle (step 2). 15 steps | Replace Fig. 2 with `videos/blog-images/original.png` and fix the intro text. |
| "verifies Nidhi CM in the Data Protection Board's registry" | Rule 4(2)(a): the Board publishes registered CMs **on its website**. No registry API is known. The draft uses a **signed registry snapshot** as a stand-in (DIR-002/006) | Say "registry (published list)". |
| "Nidhi CM and Kaveri CM handle no personally identifiable information" | The handle and the principal-to-token mapping are held by CM-A (PRI-002). What the Rules require is that CMs cannot **read the contents** of shared personal data (First Schedule Part B item 2) | Reword: "no personal data content". |
| "Rules say CMs must operate as interoperable platforms without reading personal data in transit" | Part A item 9: interoperable platform, certified against standards the **Board may publish**; Part B item 2: contents not readable by the CM | Cite the items, or soften. |
| Kaveri CM described as the hotel's CM | CM-B is the CM the fiduciary connects to and **only relays** (spec 3.1.1) | Keep "relay" wording. |
| "UPI-like Open Consent Exchange Protocol" | Fine as aspiration. In the draft: "federated, with a shared registry" | Add "federated". |
| Fig. 1 | Still accurate | Optional: add "federated" to the caption. |

Copy-ready disclaimer (post already has one; extend it):
> This is a **solution design approach**, not legal advice, and has had no legal review. Entities are illustrative. When official interoperability standards are released, this draft will be withdrawn in favour of them.

## 5. Statements to keep identical across posts, README and video
* "Solution design approach, not legal advice, no legal review."
* "Federated, with a shared registry (not fully decentralised)."
* "Our proposal; the Act and Rules do not describe or require it."
* "Will be withdrawn in favour of official interoperability standards when released."
* "Consent Managers cannot read the contents of shared personal data" (Part B item 2). Avoid "no PII at all".
* Names: Nidhi CM, Kaveri CM, Deccan Grand Hotels, Rohan. The spec diagram still says "Deccan Hotels" in places; align when convenient.

## 6. Pull model: decided and added

Both modes are now in the spec (6.3). **Push:** the fiduciary sends each directive to the processor (FAN-004). **Pull:** the processor fetches its directives from a queue on the fiduciary's side and returns the same signed acknowledgement (FAN-006 to FAN-008). A fiduciary may use either mode per processor. The queue is served by the fiduciary or by the consent management platform it runs (the CMS), never by a registered Consent Manager.

Also added: the schema `processor-erasure-pending`, two OpenAPI paths, a valid and an invalid example, a "Consent Management System" glossary entry (spec 2.2), and traceability for FAN-006 to FAN-008 (tsi-dpdp-cms: PARTIAL).

**Not done yet:** a demo step and conformance vectors for pull (listed in `prep/NOTES.md`, item 11a). No implementation is claimed.

**Differences to say in Post 2:** the spec's queue items carry `erasure_request_id`, `artefact_id` and `opaque_subject_token` only; no `user_id`, `deadline` or `action_required`. The acknowledgement is a signed JWS, not a status plus `evidence_hash`.

## 7. Decided: the consent wallet (added after your note)

Your original thought stands: the consent wallet can be part of a Consent Manager's app, or of any consumer app. The draft now says so in **spec 4.5 (informative)**.

* **Rule that keeps it safe:** a wallet **holds, verifies and displays**. Giving, modifying and withdrawing consent go through the principal's **registered** Consent Manager. The issuing CM (CM-A) is the source of truth.
* **Why:** an app that itself lets a principal give, manage, review or withdraw consent may look like a Consent Manager (Act s.2(g)) and need registration. A white-label front end for a registered CM raises the no-sub-contracting question (Part B item 6). Both are `[LEGAL-REVIEW]` in the draft; I cannot settle them.
* **Privacy:** copies stay on the device, encrypted, and are not shared with the app provider.
* **Not defined yet:** a wallet API, QR hand-off, sync. Say "possible later" in Post 1.
* **Copy for Post 1:** "The wallet can live in the Consent Manager's own app, or in any consumer app. It holds signed artefacts that anyone can verify offline. Withdrawing or modifying consent still goes through the principal's registered Consent Manager."
