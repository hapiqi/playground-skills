# 知识图谱字段字典（graph.json 统一字段）

本字典说明节点、边、对齐、查询的字段与证据要求，保证「抽得准/连得对/对得齐/查得到回得去」。

## 图（顶层）

```json
{
  "case_id": "...",
  "papers": [ {"source_id": "...", "title": "...", "authors": [...], "doi": "..."} ],
  "nodes": [ ... ],
  "edges": [ ... ],
  "alignment": [ ... ],
  "queries": [ ... ],
  "uncertainty": [ ... ],
  "change_log": [ ... ]
}
```

## 节点（nodes[]）

| 字段 | 填什么 | 要求 |
| - | - | - |
| node_id | 稳定标识（如 n001） | 唯一，增量更新保留既有编号 |
| entity_type | researcher/material/method/task/metric/conclusion | 取自 `entity_vocab.json` |
| label | 规范名称 | |
| aliases | 别名/缩写/大小写变体 | 合并依据见 alignment |
| mentions[] | 每次出现：`{source_id, paragraph_id, quote}` | 每个实质节点至少一条，原文短引 |

## 边（edges[]）

| 字段 | 填什么 | 要求 |
| - | - | - |
| edge_id | 稳定标识（如 e001） | 唯一 |
| source / target | 节点 node_id | 必须已存在 |
| relation | uses/compares/outperforms/supports/contradicts/evaluates/measures/related_to | 取自 `relation_vocab.json` |
| condition | 适用条件 | 关系成立的范围 |
| strength | direct / indirect | 直接证据 vs 推断 |
| evidence | `{source_id, paragraph_id, quote}` | 必填，回原文 |

## 对齐（alignment[]）

| 字段 | 填什么 |
| - | - |
| node_ids | 参与合并/比较的节点 |
| decision | merge（合并）/ keep_separate（不合并） |
| rationale | 合并依据或不得合并的原因 |

规则：不强迫每个别名都合并；不同论文的条件/样本/数值不能合成一个结论；同名方法/材料术语不等于同一实例。

## 查询（queries[]）

至少 3 个真实查询，每个含 `query`（问题）、`result_nodes`/`result_edges`（结果子图）、`evidence`（支撑证据）、`status`（answered / undetermined）。

## 位置口径

- 位置是组织方 **JATS paragraph_id**，不是 PDF 页码；本包无 PDF 页码，不得自建页码；
- 每个实质节点/边用**独立** `source_id` + `paragraph_id` + 原文短引；
- 根 DOI/title/authors 属于第一篇，不得套到第二篇。

## 诚实边界

- 未报告 → 不填，写 `uncertainty`；
- 源内冲突 → 保留两处原文；
- 不推断图像/补充附件/底层数据里的数值；
- 无证据的关系不建立。
