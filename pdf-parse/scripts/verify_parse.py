#!/usr/bin/env python3
"""Verify parse coverage and evidence traceability.

Usage:
    python3 verify_parse.py --info INFO.json --blocks BLOCKS.json --out OUT.json

Checks:
    - every page either has extracted blocks or is listed as scanned/OCR'd;
    - blocks carry page/bbox evidence (so results can be traced back);
    - reports unreadable pages and empty pages.

Output JSON:
    {"status": "ok|partial", "checks": {...}, "unreadable_pages": [...]}
"""
import argparse
import json
import os
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--info", required=True)
    ap.add_argument("--blocks", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    info = json.load(open(args.info, encoding="utf-8")) if os.path.exists(args.info) else {}
    blocks = json.load(open(args.blocks, encoding="utf-8")) if os.path.exists(args.blocks) else {}

    n_pages = info.get("pages", 0)
    scanned = set(info.get("scanned_pages", []))
    pages_with_blocks = {p.get("page") for p in blocks.get("pages", [])}

    unreadable = [p for p in range(1, n_pages + 1) if p not in pages_with_blocks and p not in scanned]
    # evidence: every block has page + bbox
    all_blocks = [b for p in blocks.get("pages", []) for b in p.get("blocks", [])]
    with_evidence = sum(1 for b in all_blocks if b.get("page") and b.get("x0") is not None)

    checks = {
        "pages_total": n_pages,
        "pages_with_blocks": len(pages_with_blocks),
        "scanned_pages": len(scanned),
        "unreadable_pages": len(unreadable),
        "all_blocks_have_evidence": with_evidence == len(all_blocks),
        "block_count": len(all_blocks),
    }
    ok = checks["unreadable_pages"] == 0 and checks["all_blocks_have_evidence"]

    result = {"status": "ok" if ok else "partial", "checks": checks,
              "unreadable_pages": unreadable}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"status": result["status"], "checks": checks, "out": args.out},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
