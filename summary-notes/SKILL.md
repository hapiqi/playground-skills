---
name: paper-structured-notes
description: >-
  Turn a research paper into structured, source-anchored notes: a unified paper
  card (question/data/methods/findings/limitations), per-section summaries that
  follow the paper's own section order, and searchable knowledge points, each
  anchored back to page/section/block. Use whenever an agent must summarize a
  paper into reusable notes instead of one flat abstract.
---

# 文献总结与结构化笔记（Paper Summaries and Structured Notes）

把一篇真实论文变成**可复核、可复用、可检索**的结构化笔记：统一字段的论文卡片、按论文自身章节组织的章节总结、带原文锚点的知识点清单。核心保证四项：**对得上、留得住、找得回、用得上**。

## 0. 触发与适用条件

- 适用：需要把论文整理成结构化笔记（论文卡片 + 章节总结 + 知识点 + 来源回链），供后续阅读、比较、写作复用。
- 不适用：只需一段压缩后的通读摘要、不需要字段/锚点/可检索结构时——本题要求结构化结果，拒绝退化成一段通篇摘要。

## 1. 输入

运行时刻固定输入（以实际文件为准，不臆测内容）：

| 路径 | 内容 |
| --- | --- |
| `/input/case.json` | 案例定义：`case_id`、任务说明、论文 PDF 路径、输入约束、`output_contract` |
| `/input/task.md` | 题目原文（本题为文献总结与结构化笔记） |
| 论文 PDF | 路径在 `case.json` 给出；**真实 PDF，无预抽取答案层** |

先读 `/input/case.json` 与 `/input/task.md`，再读 PDF 实际内容。**不依据错误的领域标签补造内容**；标签只作检索提示。

## 2. 输出

工作目录 `/app/work`；最终结果与可编辑产物写入 `/app/output`：

| 文件 | 说明 |
| --- | --- |
| `result.json` | 结构化结果（§8），**含 `case.json` 的 `output_contract` 全部字段** + `case_id`/`status`/`sources`/`uncertainty`/`change_log` |
| `notes.json` | 可编辑结构化笔记（论文卡片 + 章节总结 + 知识点 + 证据） |
| `notes.md` | 可编辑 Markdown 笔记（人可直接读、可继续加工） |
| `notes_preview.html` | 真实渲染预览（`render_notes.py` 生成，便于评审核查） |
| `skeleton.json` | 笔记骨架 + 锚点索引（`build_notes_skeleton.py` 生成） |
| `blocks.json` / `structure.json` / `tables.json` | 版面/结构/表格中间产物（供锚点回链与复核） |

## 3. 完整工作流

### 步骤 1：读题与识别边界
读 `/input/case.json` 与 `task.md`，记录 `case_id`、PDF 路径、任务范围与 `output_contract`。写一句"本次交付什么"到 `change_log`。

### 步骤 2：提取论文结构（脚本，不耗模型请求）
```bash
python3 "$SKILL_DIR/scripts/detect_pdf.py" --pdf <PDF> --out /app/work/info.json
python3 "$SKILL_DIR/scripts/extract_layout.py" --pdf <PDF> --out /app/work/blocks.json
python3 "$SKILL_DIR/scripts/structure.py" --blocks /app/work/blocks.json --out /app/work/structure.json
python3 "$SKILL_DIR/scripts/parse_tables.py" --pdf <PDF> --out /app/work/tables.json
```
得到：按阅读顺序修正的块（多栏不串栏、页眉页脚已标记）、章节标题与层级、表格。**扫描页**按 §6 走 OCR 回退。

### 步骤 3：生成笔记骨架（脚本）
```bash
python3 "$SKILL_DIR/scripts/build_notes_skeleton.py" --structure /app/work/structure.json --out /app/work/skeleton.json
```
产出：论文卡片字段槽（空值待填）、论文自身章节列表、`anchor_index`（每个 `block_id` → 页码/章节/bbox/文本预览）、缩写候选（仅作提示，非答案）。

### 步骤 4：读证据并填写笔记（模型请求，只花在判读上）
逐节阅读 `blocks.json`/`structure.json` 的原文块，按 §5 口径填写：
- **论文卡片**：`title/authors/affiliation/research_question/data/methods/main_findings/limitations/contribution`，每项带 `anchor`（`block_id` 或 `page:N`）；
- **章节总结**：按论文自身章节（不套通用模板），每节填 `purpose/method/results/conclusion` + `anchor`；
- **知识点**：重要概念/变量/方法/结论拆成条目，统一缩写与同义表述，去重，`anchor` 回原文。

**关键规则**：每个论断、数值、变量、方法条件都要有出处；原文没有的写 `unavailable`，判断不了的写 `undetermined`，材料冲突记入 `uncertainty`。

### 步骤 5：校验与渲染（脚本）
```bash
python3 "$SKILL_DIR/scripts/verify_notes.py" --notes /app/output/notes.json --skeleton /app/work/skeleton.json --out /app/work/verify.json
python3 "$SKILL_DIR/scripts/render_notes.py" --notes /app/output/notes.json --out /app/output/notes_preview.html --title "笔记：<论文标题>"
```
`verify.json` 检查：卡片字段已填或显式标注缺失、已填项带可解析锚点、每节有总结。不通过则回到步骤 4 补。

### 步骤 6：组装交付物
把 `notes.json` 内容整理成可编辑 `notes.md`（卡片表格 + 章节总结 + 知识点 + 不确定项，逐条带锚点），写 `result.json`（§8）。保存后交给平台评审。

## 4. 笔记口径（对得上 / 留得住 / 找得回 / 用得上）

- **对得上**：章节总结的骨架 = 论文自身章节与论证顺序；不得用"背景/方法/结果/讨论"通用模板替代论文真实结构；保留章节间承接关系。
- **留得住**：研究问题、数据、方法条件（含让结论成立的前提，如温度、截断、样本量）、主要发现、局限全部入卡片；数值带单位、变量带定义。
- **找得回**：每条笔记 `anchor` 回 `block_id`/页码/bbox，粒度匹配可核验性；不是笼统的"见原文"。
- **用得上**：字段统一（可与同领域多篇并排比较）、知识点去重且无自相矛盾、缩写与同义表述统一、JSON/Markdown 可检索可继续加工。

## 5. 填写与锚点规则

- 每个 `paper_card` 字段：`value`（原文内容） + `anchor`（出处）。拿不准时保留原文短句而非转述；
- 数值/变量：写原文原样（含单位、上下标、希腊字母），不改写不近似；
- 知识点：`term` 用规范化表述，同义/缩写统一（首次出现注明全称），重复条目合并；
- 锚点粒度：论断→段落/块，数值→具体句子/图表，方法与条件→对应章节。

## 6. 异常处理

| 情形 | 处置 |
| --- | --- |
| 加密 PDF | 记录无法解密，`status=refused`，不臆造 |
| 扫描件/无文字层 | `ocr_page.py` 回退；OCR 不确定项标 `undetermined` |
| 双栏错序 | `extract_layout.py` 已按栏还原；仍存疑的跨栏续段标 `continuation` |
| 图表/公式缺失 | 记录位置，标"未转写"，不入事实 |
| 超长文 | 先交付卡片+各节一句话总结，再增量补知识点 |
| 非中文/多语 | 术语保留原文，正文笔记可用中文，注明原文表述 |

## 7. 预算与增量保存

预算：**64 次模型请求、900 秒、单次响应含推理 16384 tokens**。
- 检测/提取/骨架/校验/渲染全走脚本；模型请求只花在：读题、判读原文、填字段、写依据；
- 长文逐节落盘，先"卡片+章节总结"，再增量补知识点；
- 不足时 `status=partial`，写明未覆盖章节与未解析元素。

## 8. result.json 字段

```json
{
  "case_id": "<case.json 的 case_id>",
  "title": "<论文标题>",
  "status": "success|partial|undetermined|refused",
  "status_reason": "状态原因",
  "paper_card": { "<字段>": {"value": "...", "anchor": "b001c0000"} },
  "sections": [ {"title": "...", "page": 1, "purpose": "...", "anchor": "..."} ],
  "knowledge_points": [ {"term": "...", "definition": "...", "anchor": "...", "page": 1} ],
  "evidence": [ {"note": "哪条笔记", "anchor": "b001c0000", "page": 1, "quote": "原文短句"} ],
  "uncertainty": [ "未报告/无法判断/材料冲突" ],
  "sources": [ "实际读取的输入文件路径" ],
  "change_log": [ {"step": "步骤名", "note": "做了什么/发现什么"} ],
  "<output_contract 中的每个字段名>": "<对应真实结果>"
}
```

**若 `case.json` 声明了 `output_contract`，其每个字段名都必须出现在 `result.json` 顶层**；缺少的字段如实标注"材料未提供，无法判定"。

## 9. 诚实原则

- 不编造：缺页、乱码、OCR 不确定、工具缺失、原文未报告都如实标注；
- 不冒充：最小示例必须标"示例"，不冒充正式案例结果；
- 不臆断：结论写成原文支持的事实，无法判断写"无法判断"；
- 可复核：每条笔记带锚点，可回到原文核对。

## 10. 最小调用示例（示例，非正式案例结果）

输入 `case.json`（示意）：
```json
{ "case_id": "example-note", "material": "/input/example.pdf", "output_contract": ["paper_card", "sections"] }
```
示例论文（示意，一段两栏）：
> 左栏 "1 Introduction / We study the radial distribution function g(r) of liquid Ag."　右栏 "3 Results / g(r) peaks at 2.75 Å at 300 K."

调用（示意）：
```bash
python3 "$SKILL_DIR/scripts/detect_pdf.py" --pdf /input/example.pdf --out /app/work/info.json
python3 "$SKILL_DIR/scripts/extract_layout.py" --pdf /input/example.pdf --out /app/work/blocks.json
python3 "$SKILL_DIR/scripts/structure.py" --blocks /app/work/blocks.json --out /app/work/structure.json
python3 "$SKILL_DIR/scripts/build_notes_skeleton.py" --structure /app/work/structure.json --out /app/work/skeleton.json
# 模型填写 notes.json（示例结果，标注为示例）
python3 "$SKILL_DIR/scripts/verify_notes.py" --notes /app/output/notes.json --skeleton /app/work/skeleton.json --out /app/work/verify.json
python3 "$SKILL_DIR/scripts/render_notes.py" --notes /app/output/notes.json --out /app/output/notes_preview.html
```
示意输出（标注为示例）：
> `notes.json.paper_card.research_question.value` = "研究液态 Ag 的径向分布函数 g(r)"，`anchor` = `b001c0000`（page 1 左栏 Introduction）。——字段、锚点、章节对齐俱全。

> 以上为示意示例，仅说明接口；正式案例由评测平台提供。

## 11. 关键方法说明

- **结构对齐**：复用版面提取（`extract_layout.py`）得到按阅读顺序修正的块与真实章节，`build_notes_skeleton.py` 据此生成"论文自身章节"骨架，避免通用模板；
- **字段化卡片 + 锚点索引**：`anchor_index` 把 `block_id` 映射到页码/章节/bbox，笔记每条锚点可回原文；
- **知识点候选 + 去重**：缩写候选供提示，规范化与去重由模型执行、`verify_notes.py` 校验锚点与覆盖；
- **可复核渲染**：`verify_notes.py` 校验字段/锚点/章节覆盖，`render_notes.py` 生成 HTML 预览。

依赖与安装见 `README.md`。
