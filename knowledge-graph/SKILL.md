---
name: literature-knowledge-graph
description: >-
  Build a source-anchored knowledge graph from a research-paper corpus: extract
  real entities and relations with evidence, align entities across papers with
  merge/keep-separate rationale, export GraphML/CSV/JSON, and answer traceable
  queries. Use whenever an agent must turn paper claims into a queryable,
  evidence-bound graph rather than a flat summary.
---

# 文献知识图谱构建（Knowledge Graphs from Research Literature）

把一批论文转成**带证据的节点与边**，支持实体对齐、来源绑定、图谱导出与真实查询。核心保证四项：**抽得准、连得对、对得齐、查得到回得去**。

## 0. 触发与适用条件

- 适用：从论文语料抽取实体/关系、绑定证据、跨篇对齐、导出可查询图谱。
- 不适用：只需整段摘要、不需要节点/边/证据/对齐时——本题要求可查询图谱，拒绝退化成一段文字。

## 1. 输入（重要：本题是文本语料，不是 PDF）

运行时刻输入（以实际文件为准）：

| 路径 | 内容 |
| --- | --- |
| `/input/case.json` | 案例定义：`case_id`、任务说明、`output_contract` |
| `/input/task.md` | 题目原文（本题为文献知识图谱构建） |
| `/input/corpus-manifest.json` | 各论文 DOI、作者、来源哈希、许可证 |
| `/input/material.json` | 两篇正文段落的汇总索引 |
| `/input/primary-material.json` | 第一篇论文（原论文） |
| `/input/secondary-material.json` | 第二篇论文（新增论文） |

**硬性约束（违反即错）**：

1. 两篇是**独立真实论文**，不是同一篇的两种格式；**根 DOI/title/authors 属于第一篇，不得套到第二篇**；
2. 位置是组织方 **JATS paragraph_id**，**不是 PDF 页码**；本包无 PDF 页码，不得自建"页 1"；
3. 每个实质节点/边用**独立** `source_id` + `paragraph_id` + 原文短引；
4. 正文行内公式/上下标已线性化；不提供图像像素、补充附件、底层临床/实验数据，**不推断其中数值**；
5. 未报告与源内冲突要明确保留，不得补齐。

先读 `/input/case.json` 与 `task.md`，再读实际语料。**不依据错误的领域标签补造内容**。

## 2. 输出

工作目录 `/app/work`；最终结果写入 `/app/output`：

| 文件 | 说明 |
| --- | --- |
| `result.json` | 结构化结果（§8），**含 `case.json` 的 `output_contract` 全部字段** + `case_id`/`status`/`sources`/`uncertainty`/`change_log` |
| `graph.json` | 可编辑图谱（papers/nodes/edges/alignment/queries，见 `templates/graph_schema.md`） |
| `graph.graphml` / `nodes.csv` / `edges.csv` | 可读图谱导出（`export_graph.py`） |
| `verify.json` | 校验结果（`validate_graph.py`） |
| `corpus_inventory.json` | 输入语料清单（`corpus_inventory.py`） |

## 3. 完整工作流

### 步骤 1：读题与盘点语料
读 `/input/case.json` 与 `task.md`，记录 `case_id` 与 `output_contract`。然后：
```bash
python3 "$SKILL_DIR/scripts/corpus_inventory.py" --input /input --out /app/work/corpus_inventory.json
```
读 `corpus-manifest.json`（各论文 DOI/作者/许可证/哈希）与 `material.json`（段落索引）与两篇正文。**先认准每篇的 `source_id` 与 `paragraph_id` 体系**。

### 步骤 2：抽实体（抽得准）
读两篇正文，按 `templates/entity_vocab.json` 的 6 类抽实体：researcher / material / method / task / metric / conclusion。规则：
- 实体必须是**原文真实出现**的科研对象，不是模型凭常识补全的概念；
- 每个实体保留 `mentions[]`：每次出现记 `{source_id, paragraph_id, quote}`（原文短引）；
- 区分**作者自述**与**他人转述**（后者列入转述来源，不并入作者自己的结论）。

### 步骤 3：抽关系（连得对）
按 `templates/relation_vocab.json` 建边：uses / compares / outperforms / supports / contradicts / evaluates / measures / related_to。规则：
- 只建立**有证据支持**的关系，共现/综述转述/推测不是直接证据；
- 明确关系**方向**（source→target）与 `condition`（适用条件）；
- `strength` 标 direct / indirect；证据必须能回到原文。

### 步骤 4：跨篇对齐（对得齐）
处理别名/缩写/大小写/全称简称/同名冲突：
- **不强迫每个别名都合并**；合并需在 `alignment[]` 写 `decision=merge` + `rationale`；
- **同名方法/材料术语不等于同一物理样品/模型实例/数据集/实验条件**——不能判定的写 `keep_separate` + 理由；
- **不同论文的条件/样本/数值结果不能合成一个结论**；
- 冲突/不同对象记录在 `uncertainty`。

### 步骤 5：绑定来源 + 导出（追得回 / 读得懂）
```bash
python3 "$SKILL_DIR/scripts/validate_graph.py" --graph /app/output/graph.json --entity-vocab "$SKILL_DIR/templates/entity_vocab.json" --relation-vocab "$SKILL_DIR/templates/relation_vocab.json" --out /app/work/verify.json
python3 "$SKILL_DIR/scripts/export_graph.py" --graph /app/output/graph.json --outdir /app/output
```
`validate_graph.py` 检查：节点有实体类型+提及证据、边有受控关系+证据、对齐记录、≥3 查询。不通过则回补。

### 步骤 6：查询（查得到回得去）
在 `graph.json.queries[]` 写**≥3 个真实执行的查询**（见 `templates/query_templates.md`），每个含问题、结果节点/边、支撑证据、`status`（answered / undetermined）。用 `query_graph.py` 复现：
```bash
python3 "$SKILL_DIR/scripts/query_graph.py" --graph /app/output/graph.json --op node --term "<label>"
python3 "$SKILL_DIR/scripts/query_graph.py" --graph /app/output/graph.json --op neighbors --node n001
python3 "$SKILL_DIR/scripts/query_graph.py" --graph /app/output/graph.json --op relation --rel uses
python3 "$SKILL_DIR/scripts/query_graph.py" --graph /app/output/graph.json --op verify
```

### 步骤 7：组装交付物
把 `graph.json` 内容写进 `result.json`（§8），连同 GraphML/CSV 交付。

## 4. 增量更新口径

新论文加入时：保留既有 `node_id`/`edge_id`；新增节点用新编号；在 `alignment[]` 说明**新增、合并、冲突**的处置；导出可读图谱文件（GraphML/CSV）。

## 5. 图谱字段与受控词表

- 实体类型：`templates/entity_vocab.json`（6 类）；
- 关系类型：`templates/relation_vocab.json`（8 类）；
- 字段定义：`templates/graph_schema.md`（节点/边/对齐/查询的完整字典）。

## 6. 异常处理

| 情形 | 处置 |
| --- | --- |
| 语料文件缺失/不可读 | 记录缺失文件，`status=partial`，不臆造 |
| 实体同名无法判定同/异 | `alignment.decision=keep_separate` + 理由 |
| 关系证据不足/只有共现 | 不建边，列入 `uncertainty` |
| 源内冲突 | 保留两处原文，`contradicts` 边 + 两处证据 |
| 查询无结果/关系不确定 | `status=undetermined` + 说明 |
| 数值在图像/附件中 | 不推断，标注"未提供" |

## 7. 预算与增量保存

预算：**64 次模型请求、900 秒、单次响应含推理 16384 tokens**。
- 盘点/校验/导出/查询全走脚本；模型请求只花在：读语料、抽实体/关系、判对齐、写证据；
- 先交付"每篇的实体+关系+证据"，再跨篇对齐、再查询；
- 不足时 `status=partial`，写明未覆盖的段落/关系/查询。

## 8. result.json 字段

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success|partial|undetermined|refused",
  "status_reason": "状态原因",
  "papers": [ {"source_id": "...", "title": "...", "authors": [...], "doi": "..."} ],
  "nodes": [ {"node_id": "n001", "entity_type": "material", "label": "...",
              "aliases": [], "mentions": [{"source_id": "...", "paragraph_id": "...", "quote": "..."}]} ],
  "edges": [ {"edge_id": "e001", "source": "n001", "target": "n002", "relation": "uses",
              "condition": null, "strength": "direct",
              "evidence": {"source_id": "...", "paragraph_id": "...", "quote": "..."}} ],
  "alignment": [ {"node_ids": ["n001","n010"], "decision": "merge|keep_separate", "rationale": "..."} ],
  "queries": [ {"query": "...", "result_nodes": [], "result_edges": [], "evidence": [], "status": "answered|undetermined"} ],
  "uncertainty": [],
  "sources": ["实际读取的输入文件路径"],
  "change_log": [ {"step": "步骤名", "note": "做了什么/发现什么"} ],
  "<output_contract 中的每个字段名>": "<对应真实结果>"
}
```

**若 `case.json` 声明了 `output_contract`，其每个字段名都必须出现在 `result.json` 顶层**。

## 9. 诚实原则

- 不补全：实体/关系忠实原文，不凭常识造节点；
- 不越界：不推断图像/附件/底层数据；不把两篇的条件/样本/数值合成一个结论；
- 不对齐即合并：不能判定同/异的同名术语保持分离并说明；
- 可复核：每个节点/边带 source_id + paragraph_id + 原文短引。

## 10. 最小调用示例（示例，非正式案例结果）

输入（示意）：
```json
{ "case_id": "example-kg", "output_contract": ["papers", "nodes", "edges", "queries"] }
```
示意语料（标注为示例）：
> `corpus-manifest.json`：两篇论文（DOI/作者/许可证）；`material.json`：段落索引；`primary-material.json`/`secondary-material.json`：正文段落。

调用（示意）：
```bash
python3 "$SKILL_DIR/scripts/corpus_inventory.py" --input /input --out /app/work/corpus_inventory.json
# 模型抽取实体/关系/对齐，生成 /app/output/graph.json（示例）
python3 "$SKILL_DIR/scripts/validate_graph.py" --graph /app/output/graph.json --entity-vocab "$SKILL_DIR/templates/entity_vocab.json" --relation-vocab "$SKILL_DIR/templates/relation_vocab.json" --out /app/work/verify.json
python3 "$SKILL_DIR/scripts/export_graph.py" --graph /app/output/graph.json --outdir /app/output
python3 "$SKILL_DIR/scripts/query_graph.py" --graph /app/output/graph.json --op node --term "silver"
```
示意输出（标注为示例）：
> `graph.json.nodes[0]` = `{node_id: n001, entity_type: material, label: "liquid silver", mentions: [{source_id: "10.0000/paper1", paragraph_id: "p1-3", quote: "liquid silver near its melting point"}]}`

> 以上为示意示例，仅说明接口；正式案例由评测平台提供。

## 11. 关键方法说明

- **语料盘点**：`corpus_inventory.py` 防御式读取 manifest/material，认准 source_id/paragraph_id；
- **受控词表 + 校验**：`entity_vocab.json`/`relation_vocab.json` 约束类型，`validate_graph.py` 检查证据/对齐/查询；
- **标准导出**：`export_graph.py` 生成 GraphML/CSV/JSON；
- **查询复现**：`query_graph.py` 支持 node/neighbors/relation/verify 四类操作。

依赖与安装见 `README.md`。
