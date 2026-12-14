# Literature Knowledge Graph — 使用与方法说明

用「盘点语料 → 抽实体关系 → 跨篇对齐 → 校验导出 → 查询」链路，把论文语料转成带证据的可查询知识图谱。

## 1. 依赖与安装

| 依赖 | 用途 | 缺失时行为 |
| --- | --- | --- |
| Python 3.8+ | 所有脚本 | 必需 |

脚本均为纯 Python 标准库（GraphML/CSV/JSON 手写序列化，无需图库/rdflib）。运行时刻设 `$SKILL_DIR` 为 SKILL.md 所在目录。

## 2. 调用步骤

见 `SKILL.md` §3。命令摘要：

```bash
python3 "$SKILL_DIR/scripts/corpus_inventory.py" --input /input --out /app/work/corpus_inventory.json
# 模型抽取实体/关系/对齐，生成 /app/output/graph.json
python3 "$SKILL_DIR/scripts/validate_graph.py" --graph /app/output/graph.json \
  --entity-vocab "$SKILL_DIR/templates/entity_vocab.json" \
  --relation-vocab "$SKILL_DIR/templates/relation_vocab.json" --out /app/work/verify.json
python3 "$SKILL_DIR/scripts/export_graph.py" --graph /app/output/graph.json --outdir /app/output
python3 "$SKILL_DIR/scripts/query_graph.py" --graph /app/output/graph.json --op node --term "<label>"
python3 "$SKILL_DIR/scripts/query_graph.py" --graph /app/output/graph.json --op neighbors --node n001
python3 "$SKILL_DIR/scripts/query_graph.py" --graph /app/output/graph.json --op relation --rel uses
python3 "$SKILL_DIR/scripts/query_graph.py" --graph /app/output/graph.json --op verify
```

## 3. 输入输出

- 输入：`/input/case.json`、`task.md`、`corpus-manifest.json`、`material.json`、`primary-material.json`、`secondary-material.json`（两篇独立论文文本，JATS 段落）。
- 输出：`/app/output/` 下 `result.json`（含 `output_contract` 全部字段）、`graph.json`、`graph.graphml`、`nodes.csv`、`edges.csv`；`/app/work/` 下 `verify.json`、`corpus_inventory.json`。

## 4. 关键方法与口径

- **语料盘点**：`corpus_inventory.py` 防御式读 manifest/material，认准各论文 `source_id` 与 `paragraph_id`；
- **受控词表**：`entity_vocab.json`（6 类实体）、`relation_vocab.json`（8 类关系）；
- **证据绑定**：每个实质节点/边用独立 source_id + paragraph_id + 原文短引；
- **跨篇对齐**：别名合并需 rationale；同名术语不能判定同/异则 `keep_separate`；不把两篇的条件/样本/数值合成一个结论；
- **校验导出查询**：`validate_graph.py`（证据/对齐/查询）、`export_graph.py`（GraphML/CSV/JSON）、`query_graph.py`（node/neighbors/relation/verify）。

## 5. 适用场景与限制

- 适用：多篇论文语料（JATS/JSON 段落）的实体关系抽取、跨篇对齐、图谱导出与查询。
- 限制：实体/关系/对齐判断由模型完成（受预算约束）；不推断图像/补充附件/底层数据；位置只用 JATS paragraph_id（无 PDF 页码）；同名跨篇实体不能判定时不合并。

## 6. 失败处理与自查

- 失败：脚本返回非零码并打印原因；语料缺失/不可读逐项记录。
- 自查：`verify.json` 的 `checks`（nodes_ok / edges_ok / alignment_records / queries_answered）与 `problems`；`query_graph.py --op verify` 检查查询结果一致性。
