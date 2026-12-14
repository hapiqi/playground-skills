#!/usr/bin/env python3
"""Detect the basic properties of an input PDF.

Usage:
    python3 detect_pdf.py --pdf PDF --out OUT.json

Detects: page count, whether a text layer exists (and per-page char counts),
whether the file is encrypted, and whether pages look scanned (no text layer).
Uses `pdfinfo` and `pdftotext`. Output JSON:

    {"pdf": ..., "pages": N, "encrypted": bool, "text_layer": bool,
     "scanned_pages": [page numbers with no text], "per_page_chars": [...]}
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    if not os.path.exists(args.pdf):
        print(json.dumps({"status": "refused", "detail": f"PDF not found: {args.pdf}"}))
        sys.exit(2)

    pages = 0
    encrypted = False
    if shutil.which("pdfinfo"):
        p = run(["pdfinfo", args.pdf])
        if p.returncode == 0:
            m = re.search(r"Pages:\s+(\d+)", p.stdout)
            pages = int(m.group(1)) if m else 0
            encrypted = "Encrypted: yes" in p.stdout

    per_page = []
    if shutil.which("pdftotext"):
        p = run(["pdftotext", "-enc", "UTF-8", args.pdf, "-"])
        if p.returncode == 0:
            chunks = p.stdout.split("\f")
            # pdftotext emits a trailing form-feed, producing one empty tail chunk
            while chunks and chunks[-1].strip() == "":
                chunks.pop()
            per_page = [len(c.strip()) for c in chunks]
            if pages == 0:
                pages = len(per_page)
            # trust pdfinfo's page count; pad/truncate to it
            if pages > 0 and len(per_page) != pages:
                per_page = (per_page + [0] * pages)[:pages]

    scanned = [i + 1 for i, c in enumerate(per_page) if c < 40]
    has_text = any(c >= 40 for c in per_page)

    result = {
        "pdf": args.pdf,
        "pages": pages,
        "encrypted": encrypted,
        "text_layer": has_text,
        "scanned_pages": scanned,
        "per_page_chars": per_page,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"status": "ok", "pages": pages, "text_layer": has_text,
                      "scanned_pages": len(scanned), "encrypted": encrypted,
                      "out": args.out}, ensure_ascii=False))


if __name__ == "__main__":
    main()
