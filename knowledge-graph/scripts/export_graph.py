#!/usr/bin/env python3
"""Export a knowledge graph to readable, reusable formats.

Usage:
    python3 export_graph.py --graph GRAPH.json --outdir DIR

Writes:
    DIR/graph.json     -- normalized graph (nodes/edges/alignment/queries)
    DIR/nodes.csv      -- node list (node_id, entity_type, label, aliases)
    DIR/edges.csv      -- edge list (edge_id, source, target, relation, condition, strength)
    DIR/graph.graphml  -- GraphML (directed, labels + entity_type + relation)

Pure Python (no graph library required); CSV/GraphML are hand-serialized.
"""
import argparse
import csv
import json
import os
import sys


def esc(s):
    return (str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--graph", required=True)
    ap.add_argument("--outdir", required=True)
    args = ap.parse_args()

    g = json.load(open(args.graph, encoding="utf-8"))
    nodes = g.get("nodes", [])
    edges = g.get("edges", [])
    os.makedirs(args.outdir, exist_ok=True)

    # JSON
    with open(os.path.join(args.outdir, "graph.json"), "w", encoding="utf-8") as f:
        json.dump(g, f, ensure_ascii=False, indent=2)

    # CSV nodes
    with open(os.path.join(args.outdir, "nodes.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["node_id", "entity_type", "label", "aliases"])
        for n in nodes:
            w.writerow([n.get("node_id"), n.get("entity_type"), n.get("label"),
                        ";".join(n.get("aliases", []) or [])])

    # CSV edges
    with open(os.path.join(args.outdir, "edges.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["edge_id", "source", "target", "relation", "condition", "strength"])
        for e in edges:
            w.writerow([e.get("edge_id"), e.get("source"), e.get("target"),
                        e.get("relation"), e.get("condition"), e.get("strength")])

    # GraphML
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<graphml xmlns="http://graphml.graphdrawing.org/xmlns">',
             '  <key id="label" for="node" attr.name="label" attr.type="string"/>',
             '  <key id="type" for="node" attr.name="entity_type" attr.type="string"/>',
             '  <key id="rel" for="edge" attr.name="relation" attr.type="string"/>',
             '  <key id="cond" for="edge" attr.name="condition" attr.type="string"/>',
             '  <graph edgedefault="directed">']
    for n in nodes:
        lines.append(f'    <node id="{esc(n.get("node_id"))}">')
        lines.append(f'      <data key="label">{esc(n.get("label"))}</data>')
        lines.append(f'      <data key="type">{esc(n.get("entity_type"))}</data>')
        lines.append('    </node>')
    for e in edges:
        lines.append(f'    <edge id="{esc(e.get("edge_id"))}" source="{esc(e.get("source"))}" target="{esc(e.get("target"))}">')
        lines.append(f'      <data key="rel">{esc(e.get("relation"))}</data>')
        lines.append(f'      <data key="cond">{esc(e.get("condition"))}</data>')
        lines.append('    </edge>')
    lines.append('  </graph>')
    lines.append('</graphml>')
    with open(os.path.join(args.outdir, "graph.graphml"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(json.dumps({"status": "ok", "nodes": len(nodes), "edges": len(edges),
                      "outdir": args.outdir,
                      "files": ["graph.json", "nodes.csv", "edges.csv", "graph.graphml"]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
