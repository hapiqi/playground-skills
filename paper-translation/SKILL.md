---
name: paper-translation
description: 把科研论文（或题面指定的段落区间）翻译成可核验的双语对照结果。用于需要保证术语统一、段落一一对应、公式/引用/数字单位可回溯的文献翻译任务；当任务要求“文献翻译 / 双语对照 / 术语表 / 译文核验”时使用本 Skill。不用于论文综述改写或大意摘要。
---

# 科研论文可核验翻译（paper-translation）

## 目标

把一篇真实科研论文（或题面指定的段落区间）翻译成中文，交付四样可复核的产物：

1. **段落级双语对照译文**：原文 ↔ 译文逐段对应，段号与页码可回溯；
2. **全篇锁定的术语表**：标题、摘要、正文、图注、结论使用同一译名；
3. **证据定位**：每段译文指回原文页码 / 段落 / 句子，并说明译法依据；
4. **译文核验清单**：数字单位、公式、图表编号、文献引用、否定与限定关系是否被准确保留。

不输出“大意 / 改写”，不漏段，不把不确定译法写成确定结论。

## 输入

- `/input/case.json`：案例元数据、材料路径、任务范围（全文或指定段落）、`output_contract` 字段（如有）。
- `/input/task.md`：本题题面与评分口径。
- 原始论文：PDF 或文本，路径由 `case.json` 指定（可能在 `/input/` 下）。

**先读 `case.json` 和 `task.md`，再读实际材料文件。不要凭标签猜测材料内容。**

## 输出（写到 `/app/output/`）

| 文件 | 内容 |
|---|---|
| `result.json` | 结构化结果：`case_id` + 题目 `output_contract` 要求的全部字段 |
| `translation.md` | 段落级双语对照全文 |
| `glossary.md` | 术语表（含首现位置） |
| `verification.md` | 核验结论 + 需人工确认清单 |

## 工作流程（严格按序）

工作目录用 `/app/work`，最终结果和可编辑产物放在 `/app/output`。脚本在本 Skill 的 `scripts/translate_workflow.py`，仅依赖 Python 标准库（`extract` 需系统 `pdftotext`）。

### 0. 读题与材料

1. 读 `/input/case.json`，记录 `case_id`、材料路径、任务范围、`output_contract` 字段。
2. 读 `/input/task.md`，确认评分口径（术语稳 / 段落全 / 关系准 / 可核验）。
3. 读原始论文。若为 PDF，运行：

   ```bash
   python3 scripts/translate_workflow.py extract --pdf <材料路径> --out /app/work/source.txt
   ```

   优先 `pdftotext -layout`；失败时改用 OCR 工具，并在 `result.json` 声明低置信度与 OCR 边界。

### 1. 段落切分与清单（对应“段落全”）

```bash
python3 scripts/translate_workflow.py segment --text /app/work/source.txt --out /app/work/segments.json
```

- 按页、按段落切分，每段分配唯一 ID（如 `P2-3` = 第 2 页第 3 段）。
- 跨页 / 跨栏 / 跨章节的连续段落**合并**为一段，不得重复、不得漏段、不得错位。
- 生成“段落清单”（ID、页码、类型：正文 / 标题 / 图注 / 表头 / 公式 / 参考文献）。
- 核对清单总段数与原文一致；对超长文档按章节分批处理，先落盘已完成段落。

### 2. 术语表建立与锁定（对应“术语稳”）

1. 从标题、摘要、正文、图注、结论抽取领域术语、专有名词、缩写。
2. 为每个术语确定**唯一译名**，写入 `/app/work/glossary.json`：

   ```json
   [{"id": "T1", "source": "spurious correlation", "translation": "伪相关", "note": "统计术语"}]
   ```

3. 术语表一经确定即“锁定”：全篇必须使用该译名，不得中途更换；缩写首次出现给出“全称（缩写）”并保持一致。
4. 一词多义（不同上下文不同译法）时，在表中拆为多条并写明适用条件。
5. 术语表是**强制中间产物**，不是可选；它必须能被后续翻译与核验真正执行。

### 3. 逐段翻译（对应“双语对照”与“关系准”）

按段落顺序翻译，每段处理：

1. **携带上下文**：已锁定术语表 + 上文已定缩写 / 指代 + 本节标题语境。
2. **保护不译 / 照抄的元素**：公式（`$...$`、`\[...\]`）、文献引用标记（`[1]`、`[12,14]`）、图表编号（Fig. 1、Table 2）、DOI、专有名词；数字与单位数值必须一致。
3. **关系核对**：指代对象、否定（not/no/never）、限定（only/unless/except）、因果（because/therefore）、让步（although/whereas）必须与原文一致，不得翻转或弱化。
4. **输出段落对象**：

   ```json
   {
     "id": "P2-3",
     "source_page": 2,
     "source_text": "...",
     "translation": "...",
     "terms_used": ["T1"],
     "uncertain": false,
     "note": ""
   }
   ```

5. 无法确认的译法：`uncertain=true`，`note` 写清“哪一句、为什么不确认”；不得含混带过。

### 4. 术语一致性与完整性自检（对应“可核验”）

```bash
python3 scripts/translate_workflow.py verify \
  --translation /app/work/translation.json \
  --glossary /app/work/glossary.json \
  --out /app/work/verification.json
```

脚本机械检查：锁定术语是否始终用同一译名；段落是否一一对应（无漏段 / 重段 / 空译文）；数字单位、公式、`[n]` 引用、Fig./Table 编号是否保留。脚本报出的问题**逐条修复或明确标注为需人工确认**，不得忽略。

### 5. 生成交付文件

1. `translation.md`：每段 = 段号 + 原文（带页码）+ 译文 + 术语标注 + 不确定标注。
2. `glossary.md`：术语表（含首现位置）。
3. `verification.md`：核验结论 + 需人工确认清单。
4. `result.json`：

   ```bash
   python3 scripts/translate_workflow.py assemble \
     --case-id <case_id> \
     --translation /app/work/translation.json \
     --glossary /app/work/glossary.json \
     --verification /app/work/verification.json \
     --status success \
     --summary "..." \
     --out /app/output/result.json
   ```

   `result.json` 必须包含 `case_id`，并补齐 `case.json` 中 `output_contract` 声明的所有字段；字段缺失时按本节结构补齐：`case_id`、`status`、`summary`、`translation`（段数组）、`glossary`、`verification`、`sources`、`uncertainty`、`change_records`。

### 6. 状态与边界（诚实）

- 全部完成 → `status="success"`。
- 部分完成（如某页扫描件不可识别）→ `status="partial"`，写清哪些段落完成、哪些缺失及原因。
- 无法判断 / 拒答 → `status="unable"` / `"refused"` + 原因。
- 不确定项、材料冲突、未报告项必须单列在 `uncertainty`，不得写成事实。

## 异常处理

| 情况 | 处置 |
|---|---|
| 文字层缺失 / 扫描件 | 改用 OCR 工具；识别置信度低的段落标 `uncertain`，并在 `result.json` 声明 OCR 边界 |
| 公式 / 表格为图片 | 保留为图片引用并标注“公式为图片，未转写”，**不得编造 LaTeX** |
| 参考文献无法解析 | 按原文照抄引用标记，核验清单标注“参考文献条目未解析” |
| 原文残缺 / 语言混杂 | 按可见内容翻译，缺失处标注 `[原文缺失]` |
| 超长文献超出单次预算 | 按章节分批翻译，先保存已完成段落（`partial`）再续译；每次结束都落盘，不重头再来 |
| 依赖缺失（`pdftotext` 不在） | 走 OCR 或标 `partial`，明确写出缺失的依赖 |

## 最小调用示例（示意，非正式案例）

输入 `case.json`（示意）：

```json
{"case_id": "demo", "material": "demo.pdf", "range": "abstract+introduction"}
```

调用（示意，非正式案例结果）：

```bash
python3 scripts/translate_workflow.py extract --pdf demo.pdf --out /app/work/source.txt
python3 scripts/translate_workflow.py segment --text /app/work/source.txt --out /app/work/segments.json
# 随后按 §2–§5：建术语表 → 逐段翻译 → verify 自检 → assemble 写 result.json
```

示意输出 `result.json` 片段（**标注为示例，不是正式案例答案**）：

```json
{"case_id": "demo", "status": "success", "translation": {"segments": [
  {"id": "P1-1", "source_page": 1, "source_text": "...", "translation": "...（示意）", "uncertain": false}
]}}
```

## 限制与说明

- 本 Skill 只做“翻译 + 双语对照 + 核验”，不做文献综述改写或摘要。
- 术语表与段落清单是强制中间产物；脚本是机械辅助，翻译判断仍由 Agent 依据原文完成。
- 正式案例、白板与评测由平台提供；本 Skill 不包含任何预制答案、测试成绩或运行日志。
