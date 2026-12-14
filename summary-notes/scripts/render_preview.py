#!/usr/bin/env python3
"""Render selected PDF pages (and, optionally, block regions) to PNG previews.

Usage:
    python3 render_preview.py --pdf PDF --outdir DIR [--pages "1,2"] [--blocks BLOCKS.json]

Renders whole pages to preview-N.png. When --blocks is given, also draws the
detected column/block boxes onto the page image (evidence that reading order
and region mapping are traceable). Uses pdftoppm and Pillow; falls back to
ghostscript when pdftoppm is missing.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def parse_pages(spec):
    nums = set()
    for part in (spec or "1").split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            nums.update(range(int(a), int(b) + 1))
        else:
            nums.add(int(part))
    return sorted(nums)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--pages", default="1")
    ap.add_argument("--blocks", default=None)
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    pages = parse_pages(args.pages)
    made = []

    if shutil.which("pdftoppm"):
        for pg in pages:
            r = run(["pdftoppm", "-png", "-r", "110", "-f", str(pg), "-l", str(pg),
                     args.pdf, os.path.join(args.outdir, f"page-{pg:03d}")])
            # pdftoppm appends the page number: page-001-1.png
            png = os.path.join(args.outdir, f"page-{pg:03d}-{pg}.png")
            if r.returncode == 0 and os.path.exists(png):
                made.append((pg, png))
    elif shutil.which("gs"):
        for pg in pages:
            png = os.path.join(args.outdir, f"page-{pg:03d}.png")
            r = run(["gs", "-sDEVICE=png16m", "-r110", f"-dFirstPage={pg}", f"-dLastPage={pg}",
                     "-o", png, args.pdf])
            if r.returncode == 0 and os.path.exists(png):
                made.append((pg, png))

    # optionally draw block boxes for evidence
    if args.blocks and os.path.exists(args.blocks) and made:
        try:
            from PIL import Image, ImageDraw
        except Exception:
            Image = None
        if Image:
            data = json.load(open(args.blocks, encoding="utf-8"))
            for pg, png in made:
                page_meta = next((p for p in data.get("pages", []) if p["page"] == pg), None)
                if not page_meta:
                    continue
                img = Image.open(png).convert("RGB")
                W, H = img.size
                sx, sy = W / page_meta["width"], H / page_meta["height"]
                d = ImageDraw.Draw(img)
                for b in page_meta.get("blocks", []):
                    if b.get("header_footer"):
                        continue
                    d.rectangle([b["x0"] * sx, b["y0"] * sy, b["x1"] * sx, b["y1"] * sy],
                                outline=(200, 60, 60), width=2)
                img.save(png)

    print(json.dumps({"status": "ok" if made else "partial",
                      "pages": [p for p, _ in made],
                      "files": [f for _, f in made]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
