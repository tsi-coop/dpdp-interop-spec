## 7. Security, Privacy & Audit Controls

* **[SEC-001]** **Transport authentication:** All CM-to-CM and CM-to-Fiduciary API calls MUST use TLS 1.2+ with mutual authentication (mTLS). The binding of a client certificate to a registered entity (e.g. a `cm_id` in a SAN) is not yet specified and is to be defined in a later revision. RFC 8705 covers OAuth certificate-bound tokens and is relevant only if OAuth is adopted.
* **[SEC-002]** **Replay Protection:** Every request MUST include `X-Request-ID` (UUIDv4) and `X-Timestamp` (ISO 8601) headers. Receivers MUST reject duplicate request IDs within a 15-minute window (`ERR_REPLAY_DETECTED`).
* **[SEC-003]** **Handle Anti-Enumeration:** Directory and consent initiation endpoints MUST NOT leak whether a specific `handle` exists prior to authenticated Data Principal consent challenge.
* **Key Rollover:** See Section 4.3, item 6.

---

