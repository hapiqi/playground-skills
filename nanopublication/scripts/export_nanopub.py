#!/usr/bin/env python3
"""Export validated assertions to machine-readable Nanopublication formats.

Usage:
    python3 export_nanopub.py --np NP.json --outdir DIR [--prefix "np"]

Writes:
    DIR/nanopubs.jsonld  -- JSON-LD (@context + @graph of assertions)
    DIR/nanopubs.trig    -- Trig (each assertion = assertion/provenance/pubinfo
                            named graphs)

Subject is emitted as a named node with rdfs:label; object is emitted as a
literal (or a typed literal when it looks numeric). Evidence and provenance are
kept as annotation properties so downstream programs can parse without cleaning.
"""
import argparse
import json
import os
import re
import sys

NUMERIC = re.compile(r"^-?[\d.]+(?:\s*[eE]-?\d+)?$")


def slugify(s, n):
    base = re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower() or "node"
    return f"{base}_{n}"


def is_literal_object(obj):
    # a plain value string -> literal; an entity reference -> IRI
    return not obj.startswith("np:") and not obj.startswith("http")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--np", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--prefix", default="np")
    args = ap.parse_args()

    data = json.load(open(args.np, encoding="utf-8"))
    assertions = data.get("assertions", [])
    source = data.get("source", {})

    os.makedirs(args.outdir, exist_ok=True)

    # ---- JSON-LD ----
    graph = []
    for i, a in enumerate(assertions):
        node = {
            "@id": f"{args.prefix}:a{i}",
            "@type": "np:Assertion",
            "np:subject": a.get("subject"),
            "np:predicate": a.get("predicate"),
            "np:object": a.get("object"),
            "np:condition": a.get("condition"),
            "np:modality": a.get("modality", "fact"),
        }
        ev = a.get("evidence") or {}
        node["np:evidenceQuote"] = ev.get("quote")
        node["np:evidenceAnchor"] = ev.get("anchor") or ev.get("block_id")
        node["np:evidencePage"] = ev.get("page")
        prov = a.get("provenance") or {}
        node["np:provenance"] = prov
        graph.append(node)
    jsonld = {
        "@context": {
            "np": "http://www.nanopub.org/nschema#",
            "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
            "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
            "np:subject": {"@type": "@id"},
            "np:predicate": {"@type": "@id"},
            "np:object": {"@type": "@id"},
        },
        "@id": f"{args.prefix}:publication",
        "np:source": source,
        "@graph": graph,
    }
    with open(os.path.join(args.outdir, "nanopubs.jsonld"), "w", encoding="utf-8") as f:
        json.dump(jsonld, f, ensure_ascii=False, indent=2)

    # ---- Trig ----
    trig = ["@prefix np: <http://www.nanopub.org/nschema#> .",
            "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
            "@prefix this: <#> .", ""]
    for i, a in enumerate(assertions):
        subj_node = f"this:{slugify(a.get('subject') or 's', i)}"
        pred = a.get("predicate") or "np:reports"
        obj = a.get("object") or ""
        trig.append(f"this:nanopub{i} {{")
        trig.append(f"  this:assertion np:hasSubject {subj_node} ;")
        trig.append(f"              np:hasPredicate <{pred}> ;")
        if is_literal_object(obj) and NUMERIC.match(obj.strip()):
            trig.append(f'              np:hasObject "{obj}"^^<http://www.w3.org/2001/XMLSchema#double> .')
        elif is_literal_object(obj):
            trig.append(f'              np:hasObject "{obj}" .')
        else:
            trig.append(f"              np:hasObject <{obj}> .")
        trig.append(f"  {subj_node} rdfs:label \"{a.get('subject') or ''}\" .")
        ev = a.get("evidence") or {}
        trig.append(f"  this:assertion np:evidenceQuote \"{ev.get('quote') or ''}\" ;")
        trig.append(f"              np:evidenceAnchor \"{ev.get('anchor') or ev.get('block_id') or ''}\" .")
        trig.append("}")
        trig.append("")
    with open(os.path.join(args.outdir, "nanopubs.trig"), "w", encoding="utf-8") as f:
        f.write("\n".join(trig) + "\n")

    print(json.dumps({"status": "ok", "assertions": len(assertions),
                      "outdir": args.outdir,
                      "files": ["nanopubs.jsonld", "nanopubs.trig"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
