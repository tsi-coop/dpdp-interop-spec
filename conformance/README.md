# Conformance

An offline verifier and a set of test vectors for the DPDP Consent Manager interoperability protocol. Every result line names the spec requirement ID it exercises (see `spec/requirements.json`).

| File | What it is |
|---|---|
| `verify.py` | Standalone verifier. Checks one bundle of signed artefacts, offline. |
| `peer.py` | Reference checks for rules about a peer's behaviour (certificate binding, role calls, registry snapshots and so on). These cannot be seen in a bundle. |
| `packs.py` | Checks for extension packs. They run only when the bundle holds that pack's artefacts. |
| `run.py` | Runs every vector and reports pass or fail by tier. |
| `make_vectors.py` | Regenerates `vectors/` from `examples/`. |
| `vectors/` | `valid/` and `invalid/` bundles, and `peer/valid/` and `peer/invalid/` cases. |

## Setup

Python 3.9 or later, and two libraries: `jsonschema` and `cryptography`.

On Debian or Ubuntu, `pip install` outside a virtual environment fails with `externally-managed-environment`. The simplest fix is the system packages:

```bash
sudo apt install python3-jsonschema python3-cryptography
```

Or use a virtual environment. This needs the venv package first, or `python3 -m venv` fails with "ensurepip is not available":

```bash
sudo apt install python3-venv        # python3.12-venv on Ubuntu 24.04
python3 -m venv .venv
source .venv/bin/activate
pip install jsonschema cryptography
```

If a failed attempt left a broken `.venv/` behind, delete it (`rm -rf .venv`) and try again. Do not use `--break-system-packages`.

Run every command below from the repository root, with the virtual environment active if you made one.

## Run the whole suite

```bash
python3 conformance/run.py
```

Valid vectors must pass. Each invalid vector must fail with at least the requirement IDs listed in its `expect_fail`. Example output:

```
PASS invalid event-seq-gap.json expected ['EVT-001'] got ['EVT-001']
PASS invalid version-field-too-new.json expected ['EXT-004'] got ['EXT-004']
RESULT core: PASS (53 requirements exercised); fiduciary-sharing/1: PASS (4 requirements exercised); ...
```

The exit code is 0 only if every vector behaved as expected. Any line starting `FAIL` is a mismatch. Use it in a script or pipeline:

```bash
python3 conformance/run.py > result.txt || echo "conformance failed"
python3 conformance/run.py | grep FAIL      # no output means all good
```

## Verify one bundle

```bash
python3 conformance/verify.py conformance/vectors/valid/direct-consent-live.json
```

```
PASS [LBS-002] event[1] is signed by the artefact's issuer, the fiduciary
PASS [STA-001] event sequence is a legal state path
PASS [SIG-004] direct consent within nbf/iat at 1795255200 and exp at 1795255200
RESULT: PASS
```

A failing bundle names the requirement that broke:

```bash
python3 conformance/verify.py conformance/vectors/invalid/event-seq-gap.json
```

```
FAIL [EVT-001] event[2] seq=3 and prev hash chain
RESULT: FAIL EVT-001
```

Exit code is 0 on PASS and 1 on FAIL. To check as of a particular time (for expiry rules), add `--now`:

```bash
python3 conformance/verify.py bundle.json --now 2026-11-21T00:00:00Z
```

## Verify your own implementation's output

1. Export a bundle from your node as JSON (shape below).
2. Obtain the JWKS out of band, from the CM directory. It is the only trust anchor; the verifier trusts no server.
3. Run `verify.py` on it.

```json
{
  "jwks": {"keys": [ ... ]},
  "pca_jws": "<compact JWS>",
  "events": ["<compact JWS>", ...],
  "erasure_request": { ... },
  "receipt_jws": "<compact JWS>",
  "verify_at": "2026-11-21T10:00:00Z"
}
```

`erasure_request`, `receipt_jws` and `verify_at` are optional. A `relay_attestations` list, if present, is checked for relay coverage (RLY-004). Look at any file under `vectors/valid/` for a working example. Fiduciary and processor keys must be in the JWKS.

Signatures use EdDSA or ES256. Payloads must be in canonical form (sorted keys, no whitespace).

## What is not covered

The verifier works on a bundle, so it cannot check anything that needs state or a network: the `jti` replay store as a live service, registry status (DIR-*), transport (SEC-*), and key rotation overlap on a running system. Rules about a peer's behaviour are covered by `peer.py` cases instead. Each case states what an implementation did, and the check compares it with the reference rule. The case kinds are listed at the top of `peer.py`.

## Peer cases

Peer cases are JSON with a `kind`. Run one directly from Python:

```bash
python3 -c "
import json, sys; sys.path.insert(0, 'conformance')
from peer import verify_peer
for rid, ok, msg in verify_peer(json.load(open('conformance/vectors/peer/valid/cert-binding-ok.json'))):
    print('PASS' if ok else 'FAIL', rid, msg)"
```

To test your node, write a case of the right `kind` that records what your node did, and run it the same way. Invalid cases carry `expect_fail`, the requirement IDs that should be reported failed.

## Add a vector

Vectors are generated, not hand-edited.

```bash
python3 tools/gen_examples.py        # refresh examples/ first, if they changed
python3 conformance/make_vectors.py  # rewrite conformance/vectors/
python3 conformance/run.py           # confirm everything still passes
```

In `make_vectors.py`, call `write(name, bundle, expect=[...], desc="...")`. With `expect` set, the file goes to `invalid/` and a conforming verifier must report those IDs as failed. Without it, the file goes to `valid/`. Signing uses the public DEMO keys, which are deterministic and must never be used for anything real.
