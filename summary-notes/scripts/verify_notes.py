#!/usr/bin/env python3
"""Verify a structured-notes deliverable for coverage and anchor validity.

Usage:
    python3 verify_notes.py --notes NOTES.json --skeleton SKELETON.json --out OUT.json

Checks:
    - paper_card fields are filled or explicitly marked unavailable;
    - each filled note carries an anchor that resolves to the anchor_index
      (block_id / page / bbox), so "找得回" is satisfiable;
    - each section has a non-empty purpose/summary;
    - reports fields missing both value and anchor.

Output JSON: {"status": "ok|partial", "checks": {...}, "problems": [...]}
"""
import argparse
import json
import os
import sys


def resolve_anchor(anchor, index):
    if not anchor:
        return False
    if isinstance(anchor, str) and anchor.startswith("b") and any(a["block_id"] == anchor for a in index):
        return True
    # allow "page:N" or bbox strings
    return isinstance(anchor, str) and (anchor.startswith("page:") or anchor.startswith("bbox:"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--notes", required=True)
    ap.add_argument("--skeleton", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    notes = json.load(open(args.notes, encoding="utf-8"))
    skel = json.load(open(args.skeleton, encoding="utf-8"))
    index = skel.get("anchor_index", [])

    problems = []
    card = notes.get("paper_card", {})
    filled = missing = anchored = 0
    for field, entry in card.items():
        if isinstance(entry, dict):
            val = entry.get("value")
            anchor = entry.get("anchor")
            if val in (None, "", []):
                missing += 1
                if not (entry.get("unavailable") or entry.get("reason")):
                    problems.append(f"paper_card.{field}: empty and no unavailable/reason")
            else:
                filled += 1
                if resolve_anchor(anchor, index):
                    anchored += 1
                else:
                    problems.append(f"paper_card.{field}: value without resolvable anchor")

    sections = notes.get("sections", [])
    sec_done = 0
    for s in sections:
        content = s.get("purpose") or s.get("summary") or s.get("method") or s.get("results") or s.get("conclusion")
        if content:
            sec_done += 1
        else:
            problems.append(f"section '{s.get('title')}': no summary")

    checks = {
        "paper_card_fields_total": len(card),
        "filled": filled,
        "missing_or_unavailable": missing,
        "anchored": anchored,
        "sections_total": len(sections),
        "sections_with_content": sec_done,
    }
    ok = filled > 0 and anchored == filled and sec_done == len(sections) and not problems

    result = {"status": "ok" if ok else "partial", "checks": checks, "problems": problems}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"status": result["status"], "checks": checks,
                      "problems": len(problems), "out": args.out}, ensure_ascii=False))


if __name__ == "__main__":
    main()
