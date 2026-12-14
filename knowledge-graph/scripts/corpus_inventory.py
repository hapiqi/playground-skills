#!/usr/bin/env python3
"""Inventory the input corpus (defensive: adapts to the actual JSON shape).

Usage:
    python3 corpus_inventory.py --input /input --out OUT.json

The fixed input is a text corpus (NOT a PDF): corpus-manifest.json (DOI, authors,
source hash, licence per paper), material.json (paragraph index), and the paper
text files (primary/secondary material). This script reads what is actually
present and reports it, without assuming an exact schema.

Output JSON:
    {"files": [...], "papers": [...], "paragraphs_guess": N, "notes": [...]}
"""
import argparse
import json
import os
import sys


def load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        return {"__error__": str(e)}


def find_papers(manifest):
    """Extract paper records from a manifest of unknown shape."""
    papers = []
    if isinstance(manifest, list):
        items = manifest
    elif isinstance(manifest, dict):
        for k in ("papers", "items", "documents", "entries", "manifest", "records"):
            if isinstance(manifest.get(k), list):
                items = manifest[k]
                break
        else:
            items = [manifest] if any(k in manifest for k in ("doi", "DOI", "title", "source_id")) else []
    else:
        items = []
    for it in items:
        if isinstance(it, dict):
            papers.append({
                "doi": it.get("doi") or it.get("DOI"),
                "title": it.get("title"),
                "authors": it.get("authors") or it.get("author"),
                "source_id": it.get("source_id") or it.get("id") or it.get("doi"),
                "license": it.get("license") or it.get("licence"),
                "hash": it.get("hash") or it.get("sha256") or it.get("source_hash"),
            })
    return papers


def count_paragraphs(obj, path=""):
    """Best-effort paragraph count for an unknown JSON structure."""
    if isinstance(obj, list):
        return sum(count_paragraphs(x, path) for x in obj)
    if isinstance(obj, dict):
        if any(k in obj for k in ("paragraph_id", "para_id", "id")) and any(
                k in obj for k in ("text", "content", "body", "paragraph")):
            return 1
        return sum(count_paragraphs(v, path) for v in obj.values())
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    files = sorted(os.listdir(args.input)) if os.path.isdir(args.input) else []
    notes = []
    papers = []
    paragraph_guess = 0

    for fn in files:
        if not fn.lower().endswith(".json"):
            continue
        path = os.path.join(args.input, fn)
        data = load_json(path)
        low = fn.lower()
        if "manifest" in low:
            papers = find_papers(data)
            if not papers:
                notes.append(f"{fn}: no papers detected (unknown manifest shape)")
        elif "material" in low:
            paragraph_guess += count_paragraphs(data)
        elif isinstance(data, dict) and data.get("__error__"):
            notes.append(f"{fn}: unreadable ({data['__error__']})")

    if not files:
        notes.append("input dir has no files")
    elif not papers and paragraph_guess == 0:
        notes.append("no recognizable corpus files found")
    result = {"files": files, "papers": papers, "paragraphs_guess": paragraph_guess,
              "notes": notes}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
