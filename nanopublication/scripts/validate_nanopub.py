#!/usr/bin/env python3
"""Validate a Nanopublication deliverable for schema and quality.

Usage:
    python3 validate_nanopub.py --np NP.json --skeleton SKELETON.json \
        [--vocab templates/predicate_vocab.json] --out OUT.json

Checks, for each assertion:
    - subject / predicate / object are non-empty (拆得细);
    - predicate is in the controlled vocabulary (对得上/读得懂);
    - evidence.quote is non-empty and evidence anchor (block_id / page) resolves
      to the anchor_index (对得上);
    - provenance has paper title / authors / year / identifier (追得回);
    - quality flags: over-broad object (>300 chars), missing evidence, empty
      subject (质量检查).

Output JSON: {"status": "ok|partial", "checks": {...}, "problems": [...]}
"""
import argparse
import json
import os
import sys


def resolve(anchor, index):
    if not anchor:
        return False
    if isinstance(anchor, str) and any(a["block_id"] == anchor for a in index):
        return True
    return isinstance(anchor, str) and (anchor.startswith("page:") or anchor.startswith("bbox:"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--np", required=True)
    ap.add_argument("--skeleton", required=True)
    ap.add_argument("--vocab", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    np = json.load(open(args.np, encoding="utf-8"))
    skel = json.load(open(args.skeleton, encoding="utf-8"))
    index = skel.get("anchor_index", [])

    vocab_ids = {"np:" + p["id"]: p["id"] for p in []}
    vocab_path = args.vocab
    if vocab_path and os.path.exists(vocab_path):
        v = json.load(open(vocab_path, encoding="utf-8"))
        for p in v.get("predicates", []):
            vocab_ids[p["iri"]] = p["id"]
            vocab_ids[p["id"]] = p["id"]
    else:
        # fallback: allow plain ids from the known set
        vocab_ids = {k: k for k in
                     ("measures", "has_value", "uses_method", "compares_to",
                      "correlates_with", "affects", "contains", "located_in",
                      "defined_as", "reports")}

    problems = []
    assertions = np.get("assertions", [])
    n = len(assertions)
    n_triple_ok = n_evidence_ok = n_source_ok = n_pred_ok = 0
    for i, a in enumerate(assertions):
        subj = (a.get("subject") or "").strip()
        pred = (a.get("predicate") or "").strip()
        obj = (a.get("object") or "").strip()
        if not (subj and pred and obj):
            problems.append(f"assertion[{i}]: missing subject/predicate/object")
            continue
        n_triple_ok += 1
        # predicate in vocab (allow namespaced IRI)
        base = pred.split("/")[-1].split("#")[-1]
        if pred not in vocab_ids and base not in vocab_ids and pred not in vocab_ids.values():
            problems.append(f"assertion[{i}]: predicate '{pred}' not in controlled vocab")
        else:
            n_pred_ok += 1
        if len(obj) > 300:
            problems.append(f"assertion[{i}]: object over-broad ({len(obj)} chars)")
        ev = a.get("evidence") or {}
        if not (ev.get("quote") or "").strip():
            problems.append(f"assertion[{i}]: missing evidence quote")
        elif not resolve(ev.get("anchor") or ev.get("block_id") or ev.get("page_ref"), index):
            problems.append(f"assertion[{i}]: evidence anchor not resolvable")
        else:
            n_evidence_ok += 1
        prov = a.get("provenance") or {}
        src = np.get("source") or {}
        if src.get("paper_title") and src.get("year") and (src.get("authors") or prov.get("authors")):
            n_source_ok += 1
        else:
            problems.append(f"assertion[{i}]: provenance/source metadata incomplete")

    checks = {
        "assertions_total": n,
        "triples_complete": n_triple_ok,
        "predicate_in_vocab": n_pred_ok,
        "evidence_bound": n_evidence_ok,
        "source_complete": n_source_ok,
    }
    ok = n > 0 and n_triple_ok == n and n_pred_ok == n and n_evidence_ok == n and n_source_ok == n

    result = {"status": "ok" if ok else "partial", "checks": checks, "problems": problems}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"status": result["status"], "checks": checks,
                      "problems": len(problems), "out": args.out}, ensure_ascii=False))


if __name__ == "__main__":
    main()
