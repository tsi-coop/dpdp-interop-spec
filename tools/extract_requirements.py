#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Extract requirement IDs from spec/*.md into spec/requirements.json and lint them.

An ID looks like **[SIG-003]**. Fails (exit 1) on duplicate IDs, or on a line that
contains an uppercase MUST outside code/headings/blockquotes without an ID.
IDs are permanent: never renumber; retire a requirement by marking it (withdrawn).
"""
import glob, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ID = re.compile(r"\*\*\[([A-Z]{2,3}-\d{3})\]\*\*")
TAG = re.compile(r"\{pack:([a-z][a-z0-9-]+/[1-9][0-9]*)\}")   # a requirement that belongs to an extension pack carries {pack:name/major}; otherwise it is Core
PACKS = ["rights-grievance", "fiduciary-sharing", "representation", "lawful-basis", "lifecycle"]
MECHANISM = ("EXT-", "DIR-008")   # the requirements that define the extension mechanism may name packs as examples
reqs, seen, errs = [], {}, []
for p in sorted(glob.glob(os.path.join(ROOT, "spec", "[0-9][0-9]-*.md"))):
    incode, sec = False, None
    for n, ln in enumerate(open(p).read().split("\n"), 1):
        if ln.strip().startswith("```"): incode = not incode; continue
        if incode: continue
        h = re.match(r"#{2,3} (\d+(?:\.\d+)?)[. ]", ln)
        if h: sec = h.group(1)
        m = ID.search(ln)
        if m:
            i = m.group(1)
            if i in seen: errs.append(f"duplicate {i}: {os.path.basename(p)}:{n} and {seen[i]}")
            seen[i] = f"{os.path.basename(p)}:{n}"
            text = ID.sub("", ln).strip(" *-0123456789.").strip()
            tag = TAG.search(ln); tier = tag.group(1) if tag else "core"
            if tier == "core" and not i.startswith(MECHANISM) and any(re.search(rf"\b{k}/[1-9]", text) for k in PACKS):
                errs.append(f"Core requirement {i} names an extension pack (EXT-003): {os.path.basename(p)}:{n}")
            reqs.append({"id": i, "tier": tier, "section": sec, "file": os.path.basename(p), "line": n, "text": text})
        elif re.search(r"\bMUST\b", ln) and not ln.startswith(("#", ">")) and "BCP 14" not in ln:
            errs.append(f"MUST without ID: {os.path.basename(p)}:{n}: {ln.strip()[:80]}")
json.dump(reqs, open(os.path.join(ROOT, "spec", "requirements.json"), "w"), indent=1, ensure_ascii=False)
open(os.path.join(ROOT, "spec", "requirements.json"), "a").write("\n")
print(f"{len(reqs)} requirements")
for e in errs: print("ERROR", e)
sys.exit(1 if errs else 0)
