---
name: paper-pdf-parsing
description: >-
  Layout-aware research PDF parsing with multi-column reading-order recovery,
  section/table structure detection, OCR fallback for scanned pages, and
  page/region evidence mapping. Use whenever an agent must turn a research PDF
  into ordered, traceable structured text (blocks, sections, tables) rather
  than one flat string.
---

# Research PDF Parsing（科研 PDF 文档解析）

把科研 PDF 解析成**有序、可溯源的结构化结果**：逐页文字提取、多栏阅读顺序还原、章节/表格结构识别、扫描页 OCR 回退，每段每表都能指回原文页码与区块。核心保证四项：**提得全、排得对、拆得清、核得回**。

## 0. 触发与适用条件

- 适用：科研论文 PDF 需要提取正文/图表题注/脚注/参考文献并保持版面顺序；双栏/多栏、跨栏跨页、扫描件、复杂表格、公式与希腊字母的解析。
- 不适用：只需给一段"看起来像全文"的文本而不需要结构/证据定位时——本题要求结构化结果，拒绝退化成一整段文本。

## 1. 输入

运行时刻固定输入（以实际文件为准，不臆测内容）：

| 路径 | 内容 |
| --- | --- |
| `/input/case.json` | 案例定义：`case_id`、任务说明、PDF 路径、输入约束、`output_contract` |
| `/input/task.md` | 题目原文（本题为 PDF 文档解析） |
| 材料 PDF | 路径在 `case.json` 给出；**真实 PDF，无预抽取答案层** |

先读 `/input/case.json` 与 `/input/task.md`，再读 PDF 实际内容。**不要依据错误的领域标签补造内容**；标签只作检索提示。

## 2. 输出

工作目录 `/app/work`；最终结果与可编辑产物写入 `/app/output`：

| 文件 | 说明 |
| --- | --- |
| `result.json` | 结构化结果（§7），**含 `case.json` 的 `output_contract` 全部字段** + `case_id`/`status`/`sources`/`uncertainty`/`change_log` |
| `blocks.json` | 版面感知的块（页/栏/bbox/文本/类型），阅读顺序已修正 |
| `structure.json` | 块分类 + 章节层级 + 表格（Markdown） |
| `tables.json` | 表格解析结果（`parse_tables.py`，`-layout` 补充） |
| `ocr/` | 扫描页 OCR 文本（如适用） |
| `parsed.md` | 可编辑的全文解析结果（章节 + 段落 + 表格 + 题注，带页码） |
| `preview-*.png` | 真实渲染预览（含块/栏证据框，见 §6） |

## 3. 完整工作流

### 步骤 1：读题与识别边界
读 `/input/case.json` 与 `task.md`，记录 `case_id`、PDF 路径、任务范围（全文/指定页）、`output_contract`。写一句"本次交付什么"到 `change_log`。

### 步骤 2：检测 PDF 属性
```bash
python3 "$SKILL_DIR/scripts/detect_pdf.py" --pdf <PDF> --out /app/work/info.json
```
得到页数、是否加密、是否有文字层、扫描页列表。**加密 PDF**：若无法解密，`status=refused` 并说明，不臆造。

### 步骤 3：版面感知提取（核心：多栏阅读顺序）
```bash
python3 "$SKILL_DIR/scripts/extract_layout.py" --pdf <PDF> --out /app/work/blocks.json
```
用 `pdftotext -bbox-layout` 取词级坐标 → 按 y 聚类成行 → 按行 x 中心最大间隙判栏 → **逐栏自左向右、栏内自上而下**输出块，并把重复出现的页眉/页脚标记出来（`header_footer=true`），避免混进正文。

### 步骤 4：结构识别与表格
```bash
python3 "$SKILL_DIR/scripts/structure.py" --blocks /app/work/blocks.json --out /app/work/structure.json
python3 "$SKILL_DIR/scripts/parse_tables.py" --pdf <PDF> --out /app/work/tables.json
```
`structure.py` 把块分类为 `heading/abstract/para/caption/table/formula/ref/other`，从编号标题重建章节层级；`extract_layout.py` 已在块内用词级坐标重建表格网格（`table_markdown`，列对齐校验剔除方程误判）。`parse_tables.py` 用 `pdftotext -layout` 作为单栏/通栏表格的补充，双栏正文被交错打断时以 bbox 网格重建结果为准。

### 步骤 5：扫描页 OCR 回退
若 `info.json` 有 `scanned_pages`：
```bash
python3 "$SKILL_DIR/scripts/ocr_page.py" --pdf <PDF> --pages "<页号>" --outdir /app/work/ocr --lang eng
```
OCR 结果并入 `parsed.md` 并在 `change_log` 标注"OCR 不确定"。OCR 工具缺失时如实标注 `partial`，不编造文字。

### 步骤 6：验证与渲染
```bash
python3 "$SKILL_DIR/scripts/verify_parse.py" --info /app/work/info.json --blocks /app/work/blocks.json --out /app/work/verify.json
python3 "$SKILL_DIR/scripts/render_preview.py" --pdf <PDF> --outdir /app/output --pages "1,2" --blocks /app/work/blocks.json
```
`verify.json` 检查：每页有块或已 OCR、每块带页码+bbox 证据、无可读但未覆盖的页。渲染预览带证据框（块/栏位置）。

### 步骤 7：组装交付物
- 生成可编辑 `parsed.md`（章节层级 + 段落 + 表格 + 题注 + 脚注 + 参考文献，逐项带页码/区块定位）；
- 写 `result.json`（§7）。

## 4. 阅读顺序与结构口径（排得对 / 拆得清）

- **多栏**：按列分栏后"逐栏自上而下"输出，不串栏、不错行；跨栏（如摘要通栏、标题通栏）由列判定自动归入对应栏；
- **页眉页脚**：`header_footer=true` 的块默认不进正文，但保留原文可溯源；
- **跨页续段**：上一页末尾无句末标点 + 下一页首行小写开头 → 标注 `continuation`，翻译/问答前先确认是否合并；
- **表格**：多行、列内对齐、≥2 字段的块按 `\s{2,}` 拆列输出 Markdown；合并单元格/多层表头若拆不准，列入 `uncertainty`，不硬猜；
- **公式**：按编号保留原文对照（`formula` 块），希腊字母/上下标从文字层原样保留，失真的列入 `uncertainty`。

## 5. 证据与边界（核得回）

每个块、每张表、每个章节都带 `page` 与 `bbox`（x0/y0/x1/y1）或 `block_id`，`parsed.md` 与 `result.json.evidence` 写回原文定位；读不出的部分（乱码、图片型表格、公式栅格化）显式标注"未解析"，不靠猜补齐。

## 6. 异常处理

| 情形 | 处置 |
| --- | --- |
| 加密 PDF | 记录无法解密，`status=refused` |
| 无文字层扫描件 | OCR 回退；OCR 工具缺失则 `partial` + 缺工具清单 |
| 图片型表格/公式 | 保留图片位置引用，标注"未转写"，列入 `uncertainty` |
| 乱码字体/特殊字符 | 保留原文字节流，标注"字符集问题"，不臆测 |
| 页码错乱/缺页 | 记录缺失页，`partial`，明确未覆盖区间 |
| 跨栏/跨页歧义 | 保留两栏原文并标注 `continuation`，交人工确认 |

## 7. result.json 字段

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success|partial|undetermined|refused",
  "status_reason": "状态原因",
  "result": { "summary": "解析覆盖情况一句话", "parsed_file": "parsed.md", "blocks_file": "blocks.json", "structure_file": "structure.json" },
  "metrics": { "pages_total": 0, "pages_with_blocks": 0, "scanned_pages": 0, "unreadable_pages": 0, "blocks_total": 0, "tables_total": 0, "sections_total": 0 },
  "evidence": [ { "block_id": "b001c0000", "page": 1, "bbox": [x0,y0,x1,y1], "kind": "para" } ],
  "uncertainty": [ "未解析/OCR 不确定/图片型元素" ],
  "sources": [ "实际读取的输入文件路径" ],
  "change_log": [ { "step": "步骤名", "note": "做了什么/发现什么" } ],
  "<output_contract 中的每个字段名>": "<对应真实结果>"
}
```

**若 `case.json` 声明了 `output_contract`，其每个字段名都必须出现在 `result.json` 顶层**；缺少的字段如实标注"材料未提供，无法判定"。

## 8. 预算与增量保存

执行预算：**64 次模型请求、900 秒、单次响应含推理 16384 tokens**。因此：
- 检测/提取/分栏/结构/表格/验证/渲染全走脚本，**模型请求只花在：读题、判断歧义、校对关键段、写依据**；
- 长文逐页落盘，先交付"每页有序块 + 章节 + 表格"，再增量校对付注/参考文献/OCR 页；
- 时间或请求不足时 `status=partial`，写明未覆盖页与未解析元素。

## 9. 诚实原则

- 不编造：缺页、乱码、图片型元素、OCR 不确定、工具缺失都如实标注；
- 不冒充：最小示例必须标"示例"，不冒充正式案例结果；
- 不臆断：`output_contract` 未提供的字段、读不出的内容写"无法判定"；
- 可复核：每块带页码+bbox，解析结果可逐条回到原文。

## 10. 最小调用示例（示例，非正式案例结果）

输入 `case.json`（示意）：
```json
{ "case_id": "example-1", "material": "/input/example.pdf", "output_contract": ["text", "structure", "evidence"] }
```
示例 PDF（示意，一段双栏文字）：
> 左栏 "Methods / We use a 2.75 Å cutoff."　右栏 "Results / The g(r) peaks at 2.75 Å."

调用（示意）：
```bash
python3 "$SKILL_DIR/scripts/detect_pdf.py" --pdf /input/example.pdf --out /app/work/info.json
python3 "$SKILL_DIR/scripts/extract_layout.py" --pdf /input/example.pdf --out /app/work/blocks.json
python3 "$SKILL_DIR/scripts/structure.py" --blocks /app/work/blocks.json --out /app/work/structure.json
python3 "$SKILL_DIR/scripts/verify_parse.py" --info /app/work/info.json --blocks /app/work/blocks.json --out /app/work/verify.json
python3 "$SKILL_DIR/scripts/render_preview.py" --pdf /input/example.pdf --outdir /app/output --pages 1 --blocks /app/work/blocks.json
```
示意输出（标注为示例）：
> `blocks.json`：左栏块 `b001c0000`（page 1, col 0）"Methods / We use a 2.75 Å cutoff."；右栏块 `b001c1000`（page 1, col 1）"Results / The g(r) peaks at 2.75 Å."——顺序正确，未串栏。

> 以上是示意示例，仅说明接口；正式案例由评测平台提供。

## 11. 关键方法说明

- **bbox 词级布局 + 分栏聚类**：用 `pdftotext -bbox-layout` 的词坐标做版面分析，按行 x 中心最大间隙判栏，还原多栏阅读顺序；
- **结构分类 + 章节重建**：标题/摘要/图题/表/公式/引用的规则分类 + 编号标题层级重建；
- **表格启发式**：列内对齐的多字段块 → Markdown 表格；
- **OCR 回退 + 证据定位**：扫描页 pdftoppm+tesseract，所有块带页码+bbox。

依赖与安装见 `README.md`。
