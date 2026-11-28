# Registry snapshot: field list for the node binding (draft 0.1)

Draft 27 Nov 2026. Working note, not yet normative. Written so that the DX Node team and the mock registry (`prep/DX-NODE-UNIT-TESTS.md`) agree on one shape from the start. The normative text (DIR-006 and a schema) follows once the node team has tried it.

**Relationship to what exists.** DIR-006 and `schemas/registry-snapshot.schema.json` define a snapshot for the REST binding: a compact JWS (`typ` `dpdp-registry+jwt`) with `iss`, `iat` and `entries[]` of Consent Managers (`cm_id`, `domain`, `status`, optional `successor_cm_id`, `jwks_uri`). That stays as it is. The node binding needs more: fiduciary and processor nodes, node keys, a short validity and a sequence number. This draft adds **optional** top-level fields and a `nodes[]` array. A REST-only verifier ignores them; a snapshot for the node binding carries both `entries[]` and `nodes[]`, and the two must agree for every CM.

## 1. The signed object

Compact JWS. Header: `typ` = `dpdp-registry+jwt`, `alg` = `EdDSA` or `ES256` (RS256 refused), `kid` = the signer's key id. The signer is the registry operator, and its key is pinned by the verifier out of band (DIR-006). Phase 1: a single signer, a static file.

## 2. Payload (top level)

| Field | Type | Req | Meaning |
|---|---|---|---|
| `iss` | https URL | yes | Registry operator (as today) |
| `iat` | NumericDate | yes | Time of issue (as today) |
| `valid_until` | NumericDate | yes for node binding | End of validity. Must be later than `iat`. Hard cap: `valid_until - iat` at most 24 hours (DIR-006's age limit); recommended 1 to 6 hours |
| `seq` | integer, at least 1 | yes for node binding | Strictly increasing per signer. A verifier refuses a snapshot whose `seq` is not greater than the one it holds |
| `environment` | `"test"` or `"production"` | yes for node binding | A node in test mode refuses a `production` snapshot at start; a production node refuses a `test` one |
| `entries[]` | as today | yes | CM entries for the REST binding |
| `nodes[]` | array, section 3 | yes for node binding | Every participant node |

## 3. `nodes[]` entry

| Field | Type | Req | Meaning |
|---|---|---|---|
| `node_id` | string | yes | Unique in the snapshot. The identity used by the node's peer signature (`X-DX-NODE-ID`) |
| `role` | `CM`, `DF`, `DP` | yes | The registry's role is the only one trusted (D5) |
| `fqdn` | DNS name | yes | Host (host only, no port or path) where the node's peer endpoint is served. The scheme is https by default; http is allowed only in test mode on the test network |
| `status` | `ACTIVE`, `RETIRING`, `SUSPENDED`, `REVOKED`, `RETIRED` | yes | As DIR-004 and CON-005 |
| `transport_public_key` | JWK | yes | Verifies the node's per-message signature (`DX-P2P-SIG-V1`). See open point 1 |
| `artefact_jwks` | JWKS | yes for CM, DF, DP | Keys that verify the JWS artefacts this node signs. Retired keys stay listed with their validity (SIG-005); a compromised key is marked (SEC-004) |
| `profile_versions` | array of strings | yes | Profile versions the node supports, for example `["1"]` |
| `cm_id` | string | role CM | Same value as the matching `entries[]` item |
| `domain` | DNS name | role CM | The handle domain, same as the matching `entries[]` item |
| `intermediary_cm_id` | string | role DF, **required** | The `cm_id` of the fiduciary's own CM (CM-B). A fiduciary calls no other CM. There is no "absent means direct" case in the node binding |
| `declared_processors` | array of `node_id` | role DF, optional | Processors the fiduciary uses; the relationship rule `caller in owner.declared_processors` reads this |
| `successor_cm_id` | string | optional | As CON-005. Not allowed on an `ACTIVE` node |
| `jwks_uri` | https URL | required when `RETIRED` | As CON-002 |

No other fields. A node entry carries no personal data, no endpoints beyond `fqdn`, and no extension list (DIR-008 keeps extensions in the directory entry).

## 4. Rules a verifier applies

1. Verify the JWS signature with the pinned signer key. Reject on failure; keep the previous snapshot.
2. `typ` and `alg` as in section 1.
3. `iat <= now <= valid_until`, and `valid_until - iat <= 24 h`. Outside this, the snapshot is not used.
4. `seq` greater than the held snapshot's. Equal or lower is refused.
5. `environment` matches the node's mode.
6. `node_id` values are unique. `cm_id` and `domain` values are unique among CM nodes.
7. Role-specific fields: `cm_id` and `domain` present for CM; `intermediary_cm_id` present, and `declared_processors` allowed, only on DF. A DF without `intermediary_cm_id` is rejected.
8. References resolve inside the snapshot: `intermediary_cm_id` names a CM node; each `declared_processors` item names a DP node; `successor_cm_id` names a CM node.
9. `successor_cm_id` is absent on `ACTIVE`; `jwks_uri` is present on `RETIRED` (CON-002, CON-005).
10. Every CM node has a matching `entries[]` item with the same `cm_id`, `domain`, `status` and `successor_cm_id`.
11. A snapshot that fails any rule is refused as a whole. A verifier never trusts part of one.

**Using the snapshot.**
- **Cache and refresh.** Keep the last good snapshot. Refresh on a schedule, at least once in half the validity. Past `valid_until` with no replacement, fail closed (the node refuses calls with the registry error).
- **Status at request time.** Check status in the cached snapshot on every call (DIR-005). A status change is seen after the next refresh.
- **Fall-back.** An `ACTIVE` or `RETIRING` node is served. A `RETIRED` node routes to its successor (at most three hops, CON-005). `SUSPENDED`, `REVOKED` or absent: refuse with `ERR_CM_NOT_REGISTERED`.

## 5. Example (shortened)

```json
{
  "iss": "https://registry.dpdp.example",
  "iat": 1795165200,
  "valid_until": 1795186800,
  "seq": 17,
  "environment": "test",
  "entries": [
    { "cm_id": "IN-DPB-CM-0014", "domain": "nidhicm.example.in", "status": "ACTIVE" },
    { "cm_id": "IN-DPB-CM-0029", "domain": "kavericm.example.in", "status": "ACTIVE" }
  ],
  "nodes": [
    { "node_id": "cm-a", "role": "CM", "fqdn": "node.nidhicm.example.in", "status": "ACTIVE",
      "transport_public_key": { "kty": "EC", "crv": "P-256", "x": "...", "y": "..." },
      "artefact_jwks": { "keys": [ { "kty": "OKP", "crv": "Ed25519", "kid": "cm-a-2026-1", "x": "..." } ] },
      "profile_versions": ["1"], "cm_id": "IN-DPB-CM-0014", "domain": "nidhicm.example.in" },
    { "node_id": "cm-b", "role": "CM", "fqdn": "node.kavericm.example.in", "status": "ACTIVE",
      "transport_public_key": { "kty": "EC", "crv": "P-256", "x": "...", "y": "..." },
      "artefact_jwks": { "keys": [ { "kty": "OKP", "crv": "Ed25519", "kid": "cm-b-2026-1", "x": "..." } ] },
      "profile_versions": ["1"], "cm_id": "IN-DPB-CM-0029", "domain": "kavericm.example.in" },
    { "node_id": "df-1", "role": "DF", "fqdn": "node.deccan.example.com", "status": "ACTIVE",
      "transport_public_key": { "kty": "EC", "crv": "P-256", "x": "...", "y": "..." },
      "artefact_jwks": { "keys": [ { "kty": "OKP", "crv": "Ed25519", "kid": "df-1-2026-1", "x": "..." } ] },
      "profile_versions": ["1"], "intermediary_cm_id": "IN-DPB-CM-0029", "declared_processors": ["dp-1"] },
    { "node_id": "dp-1", "role": "DP", "fqdn": "node.crm.example.com", "status": "ACTIVE",
      "transport_public_key": { "kty": "EC", "crv": "P-256", "x": "...", "y": "..." },
      "artefact_jwks": { "keys": [ { "kty": "OKP", "crv": "Ed25519", "kid": "dp-1-2026-1", "x": "..." } ] },
      "profile_versions": ["1"] }
  ]
}
```

`intermediary_cm_id` here uses the CM's `cm_id` (as DIR-007 does), not its `node_id`; the verifier resolves it to the CM node through `nodes[]`.

## 6. Mapping to the mock registry (unit tests)

| Mock capability | Snapshot field or rule |
|---|---|
| Test trust root, `publishWrongSigner()` | Section 1, and rule 1 of section 4 |
| `publishBadSignature()` | Rule 1 of section 4 |
| `publishExpired()`, controlled clock | Rule 3 of section 4, `valid_until` |
| `publishOutOfOrderSequence()` | Rule 4 of section 4, `seq` |
| `publishMalformed()`, a broken cross-reference | Rules 6 to 11 of section 4 |
| Entry builder, `suspend`, `revoke`, `retire(nodeId, successor)` | `status`, `successor_cm_id`, `jwks_uri` |
| A production-flagged registry refused in test mode, and the reverse | `environment` |
| Worlds `W1` to `W5` | The shape in section 5 |

## 7. Decisions (confirmed 27 Nov 2026) and what follows

1. **Transport key type: confirmed, EC P-256.** `DX-P2P-SIG-V1` today signs with SHA-256 and RSA or ECDSA. It has no Ed25519 path. To keep `PeerAuth` unchanged (decision 6), the node identity key should be **EC P-256 (or RSA)**, not Ed25519. Artefact keys are EdDSA or ES256 as the spec says. This narrows change C11: it is about publishing the existing node key in the registry and supporting ES256 artefact keys, not adding Ed25519 to the transport signature. C11 in the change spec now says so.
2. **Field names: confirmed.** `valid_until` and `seq` stay, matching the system design (6.4) and the mock registry. Snapshot freshness stays distinct from the `exp` claim of an individual JWS artefact.
3. **`fqdn` only: confirmed for phase 1.** For several nodes on one host in a local or Docker test network, give each node its own hostname (for example `cm-a.local`, `df-1.local`) on a standard container port, so no port or path field is needed. A port or path prefix would need a new field; add only if the node team needs it.
4. **Spec rollout: confirmed, after the node team's spikes (`DX-NODE-SPIKES.md`) and shape confirmation.** Then: update DIR-006, extend `registry-snapshot.schema.json` (additive), add examples and vectors, and add REG requirements.
