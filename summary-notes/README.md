# Paper Structured Notes — 使用与方法说明

用「提取结构 → 生成骨架 → 填写笔记 → 校验渲染」链路，把论文整理成统一字段的论文卡片 + 按论文自身章节组织的章节总结 + 带原文锚点的知识点清单。

## 1. 依赖与安装

| 依赖 | 用途 | 缺失时行为 |
| --- | --- | --- |
| Python 3.8+ | 所有脚本 | 必需 |
| `pdftotext`/`pdfinfo`（poppler） | 文字层 + bbox 布局 | 无则 `status=refused` |
| `pdftoppm` + `tesseract` | 扫描页 OCR | 无则扫描页 `partial`，不编造 |
| Pillow（PIL） | 渲染证据框（`render_preview.py`） | 无则只出整页 PNG |

脚本均为纯 Python 标准库；`render_notes.py` 不依赖 pandoc，直接输出 HTML。运行时刻设 `$SKILL_DIR` 为 SKILL.md 所在目录。

## 2. 调用步骤

见 `SKILL.md` §3。命令摘要：

```bash
python3 "$SKILL_DIR/scripts/detect_pdf.py" --pdf <PDF> --out /app/work/info.json
python3 "$SKILL_DIR/scripts/extract_layout.py" --pdf <PDF> --out /app/work/blocks.json
python3 "$SKILL_DIR/scripts/structure.py" --blocks /app/work/blocks.json --out /app/work/structure.json
python3 "$SKILL_DIR/scripts/parse_tables.py" --pdf <PDF> --out /app/work/tables.json
python3 "$SKILL_DIR/scripts/build_notes_skeleton.py" --structure /app/work/structure.json --out /app/work/skeleton.json
# 模型填写 /app/output/notes.json（论文卡片 + 章节总结 + 知识点，均带锚点）
python3 "$SKILL_DIR/scripts/verify_notes.py" --notes /app/output/notes.json --skeleton /app/work/skeleton.json --out /app/work/verify.json
python3 "$SKILL_DIR/scripts/render_notes.py" --notes /app/output/notes.json --out /app/output/notes_preview.html
```

## 3. 输入输出

- 输入：`/input/case.json`（`case_id`、PDF 路径、`output_contract`）、`/input/task.md`、真实论文 PDF。
- 输出：`/app/output/` 下 `result.json`（含 `output_contract` 全部字段 + `case_id`/`status`/`sources`/`uncertainty`/`change_log`）、`notes.json`、`notes.md`、`notes_preview.html`；`/app/work/` 下中间产物（`skeleton.json`、`blocks.json`、`structure.json`、`tables.json`、`verify.json`）。

## 4. 关键方法与口径

- **结构对齐**：`extract_layout.py` 做多栏阅读顺序还原，`structure.py` 识别真实章节标题，`build_notes_skeleton.py` 据此生成"论文自身章节"骨架；
- **锚点索引**：`anchor_index` 把 `block_id` 映射到页码/章节/bbox/文本预览，笔记锚点可回原文；
- **字段化**：论文卡片 9 字段统一，支持同领域多篇并排比较；
- **知识点候选**：缩写候选供提示，规范化/去重/同义合并由模型执行；
- **校验渲染**：`verify_notes.py` 检查字段/锚点/章节覆盖，`render_notes.py` 出 HTML 预览。

## 5. 适用场景与限制

- 适用：可抽取文字层或可 OCR 的科研论文；需要卡片化、分节、可检索笔记的场景。
- 限制：模型填写受预算约束（64 请求 / 900s / 16384 tokens），超长文先交付卡片+章节一句话总结；扫描件与乱码字体按 OCR/字符集如实标注；锚点解析依赖 `anchor_index`，模型新增锚点需为 `block_id` 或 `page:N` 格式。

## 6. 失败处理与自查

- 失败：脚本返回非零码并打印原因；加密/无文字层/缺工具逐项记录。
- 自查：`verify.json` 的 `checks`（filled / anchored / sections_with_content）与 `problems`；`skeleton.json.summary` 的 sections/anchor_index 计数；渲染预览 `notes_preview.html`。
