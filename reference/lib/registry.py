# SPDX-License-Identifier: Apache-2.0
"""Builds the signed test registry the four nodes trust: a compact JWS (typ dpdp-registry+jwt, EdDSA) over the node list,
plus the trust-root JWKS. Fields: spec 3.2 (DIR-009 to DIR-011) and schemas/registry-snapshot.schema.json. Test environment only."""
import base64, json, sys, time, pathlib
import config; config.require(); sys.path.insert(0, str(config.CONFORMANCE))
import verify as V
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

b64u = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()

def ed25519_jwk(priv, kid):
    raw = priv.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return {"kty": "OKP", "crv": "Ed25519", "kid": kid, "alg": "EdDSA", "use": "sig", "x": b64u(raw)}

def p256_jwk_from_cert(pem_path):
    cert = x509.load_pem_x509_certificate(pathlib.Path(pem_path).read_bytes())
    n = cert.public_key().public_numbers()
    f = lambda i: b64u(i.to_bytes(32, "big"))
    return {"kty": "EC", "crv": "P-256", "x": f(n.x), "y": f(n.y)}

def sign(priv, kid, payload):
    h = b64u(V.jcs({"alg": "EdDSA", "kid": kid, "typ": "dpdp-registry+jwt"})); p = b64u(V.jcs(payload))
    return f"{h}.{p}.{b64u(priv.sign(f'{h}.{p}'.encode()))}"

def build(nodes, signer, out_dir, validity_s=86400, seq=None):
    """nodes: list of dicts {node_id, role, fqdn, cert_pem, artefact_pub_jwk, cm_id?, domain?, intermediary_cm_id?, declared_processors?, status?}"""
    now = int(time.time()); seq = seq or now
    entries, arr = [], []
    for n in nodes:
        e = {"node_id": n["node_id"], "role": n["role"], "fqdn": n["fqdn"], "status": n.get("status", "ACTIVE"),
             "transport_public_key": p256_jwk_from_cert(n["cert_pem"]), "artefact_jwks": {"keys": [n["artefact_pub_jwk"]]}, "profile_versions": ["1"]}
        if n["role"] == "CM":
            e["cm_id"], e["domain"] = n["cm_id"], n["domain"]
            entries.append({"cm_id": n["cm_id"], "domain": n["domain"], "status": e["status"]})
        if n["role"] == "DF":
            e["intermediary_cm_id"] = n["intermediary_cm_id"]; e["declared_processors"] = n["declared_processors"]
        arr.append(e)
    payload = {"iss": "https://registry.dpdp.example.test", "iat": now, "valid_until": now + validity_s, "seq": seq, "environment": "test",
               "entries": entries, "nodes": arr}
    out = pathlib.Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "registry.jws").write_text(sign(signer["priv"], signer["kid"], payload))
    (out / "trust-root.json").write_text(json.dumps({"keys": [ed25519_jwk(signer["priv"], signer["kid"])]}))
    return payload
