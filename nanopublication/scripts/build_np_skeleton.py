#!/usr/bin/env python3
"""Build a Nanopublication skeleton: source metadata + anchor index + candidate
assertion sentences from an extracted paper structure.

Usage:
    python3 build_np_skeleton.py --structure STRUCTURE.json --out OUT.json

Produces:
    - source: candidate title/authors (to be confirmed by the agent), year and
      DOI extracted by regex (both may be None if absent);
    - anchor_index: every block -> page/section/bbox/text preview (for evidence
      binding);
    - candidate_sentences: sentence-level candidates split from body blocks,
      each carrying block_id/page/section so an assertion can point back.

The agent fills the actual subject/predicate/object triples; this script only
prepares aligned, traceable source material.
"""
import argparse
import json
import os
import re
import sys

DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+\b")
YEAR_RE = re.compile(r"\b(19|20)\d{2}\b")
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z(])")


def split_sentences(text):
    parts = SENT_SPLIT.split(text)
    return [p.strip() for p in parts if len(p.strip()) >= 20]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--structure", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    st = json.load(open(args.structure, encoding="utf-8"))
    blocks = st.get("structure", [])
    sections = st.get("sections", [])

    # anchor index + section assignment
    sec_blocks = {s.get("block_id"): s for s in sections}
    anchor_index = []
    sec_of = {}
    cur = None
    for b in blocks:
        if b.get("id") in sec_blocks:
            cur = b.get("id")
        sec_of[b.get("id")] = cur
    for b in blocks:
        anchor_index.append({
            "block_id": b.get("id"), "page": b.get("page"),
            "bbox": [b.get("x0"), b.get("y0"), b.get("x1"), b.get("y1")],
            "kind": b.get("kind"),
            "section": sec_blocks.get(sec_of[b.get("id")], {}).get("title"),
            "text_preview": (b.get("text") or "")[:160],
        })

    # source metadata candidates
    body_blocks = [b for b in blocks if b.get("kind") in ("para", "abstract", "heading", "caption", "other")]
    title = None
    authors = None
    for b in blocks[:6]:
        t = (b.get("text") or "").strip().split("\n")[0]
        if title is None and b.get("kind") != "heading":
            title = t
        elif authors is None and title is not None and b.get("kind") == "para":
            # drop pure superscript lines (e.g. affiliation markers "1", "1,2")
            lines = [ln.strip() for ln in (b.get("text") or "").split("\n")
                     if len(re.sub(r"[^A-Za-z]", "", ln.strip())) >= 3]
            authors = "; ".join(lines) if lines else None
    full_text = "\n".join((b.get("text") or "") for b in blocks)
    year_m = YEAR_RE.search(full_text)
    doi_m = DOI_RE.search(full_text)

    # candidate sentences from body blocks
    candidates = []
    sid = 0
    for b in blocks:
        if b.get("kind") not in ("para", "abstract", "heading", "other"):
            continue
        for sent in split_sentences(b.get("text") or ""):
            candidates.append({
                "sentence_id": f"s{sid:04d}", "text": sent,
                "block_id": b.get("id"), "page": b.get("page"),
                "section": sec_blocks.get(sec_of[b.get("id")], {}).get("title"),
            })
            sid += 1

    result = {
        "source": {
            "title_candidate": title,
            "authors_candidate": authors,
            "year": int(year_m.group(1)) if year_m else None,
            "doi": doi_m.group(0) if doi_m else None,
        },
        "anchor_index": anchor_index,
        "candidate_sentences": candidates,
        "summary": {"blocks": len(blocks), "anchor_index": len(anchor_index),
                    "candidate_sentences": len(candidates)},
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"status": "ok", "summary": result["summary"],
                      "source": result["source"], "out": args.out}, ensure_ascii=False))


if __name__ == "__main__":
    main()
