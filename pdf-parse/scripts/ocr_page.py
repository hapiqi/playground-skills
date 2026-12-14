#!/usr/bin/env python3
"""OCR fallback for scanned PDF pages (no usable text layer).

Usage:
    python3 ocr_page.py --pdf PDF --pages "1-3" --outdir DIR [--dpi 300] [--lang eng]

Renders pages with pdftoppm and runs tesseract per page. Writes one .txt per
page and an index.json. If tesseract/pdftoppm are missing, reports exactly what
is unavailable (never fabricates text).

Output:
    DIR/page-NNN.txt, DIR/index.json {"pages": {"1": "page-001.txt", ...}}
"""
import argparse
import json
import os
import shutil
import subprocess
import sys


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def parse_pages(spec, n_pages):
    nums = set()
    for part in (spec or "").split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            nums.update(range(int(a), int(b) + 1))
        else:
            nums.add(int(part))
    return sorted(n for n in nums if 1 <= n <= n_pages) or list(range(1, n_pages + 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--pages", default=None)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--lang", default="eng")
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    missing = [t for t in ("pdftoppm", "tesseract") if not shutil.which(t)]
    if missing:
        print(json.dumps({"status": "refused", "missing": missing,
                          "detail": "OCR tools unavailable"}, ensure_ascii=False))
        sys.exit(2)

    # page count via pdfinfo
    n_pages = 0
    if shutil.which("pdfinfo"):
        p = run(["pdfinfo", args.pdf])
        import re
        m = re.search(r"Pages:\s+(\d+)", p.stdout)
        n_pages = int(m.group(1)) if m else 0
    pages = parse_pages(args.pages, n_pages or 10**5)

    index = {}
    for pg in pages:
        png = os.path.join(args.outdir, f"page-{pg:03d}.png")
        r = run(["pdftoppm", "-png", "-r", str(args.dpi), "-f", str(pg), "-l", str(pg),
                 args.pdf, os.path.join(args.outdir, f"page-{pg:03d}")])
        if r.returncode != 0:
            continue
        txt = os.path.join(args.outdir, f"page-{pg:03d}.txt")
        t = run(["tesseract", png, txt.replace(".txt", ""), "-l", args.lang])
        if t.returncode == 0 and os.path.exists(txt):
            index[str(pg)] = os.path.basename(txt)

    with open(os.path.join(args.outdir, "index.json"), "w", encoding="utf-8") as f:
        json.dump({"pages": index}, f, ensure_ascii=False, indent=2)
    print(json.dumps({"status": "ok" if index else "partial",
                      "ocr_pages": len(index), "outdir": args.outdir}, ensure_ascii=False))


if __name__ == "__main__":
    main()
