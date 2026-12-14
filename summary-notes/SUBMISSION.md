# 阅读10｜文献总结与结构化笔记 — 作品说明

## 好任务

把论文"读薄"最常见的失败不是字数太多，而是**结构被抹平**：套一个"背景/方法/结果/讨论"通用模板，丢掉论文自身的章节与论证顺序；关键前提条件（温度、截断、样本量）漏记；每条结论只给笼统出处，事后无法核对。本任务值得做：把"对得上、留得住、找得回、用得上"变成**可执行、可复核的结构化笔记**。

## 好作品

本作品是一个**结构化笔记 Skill**（`SKILL.md` + 9 个脚本 + 模板），聚焦「论文卡片 + 章节总结 + 锚点回链」这一个明确方向。

工作流（详见 `SKILL.md` §3 与 `README.md`）：

1. **提取结构**（脚本，不耗模型请求）：`detect_pdf.py` → `extract_layout.py`（多栏阅读顺序还原）→ `structure.py`（真实章节/表格）→ `parse_tables.py`；
2. **生成骨架**：`build_notes_skeleton.py` 产出论文卡片字段槽 + 论文自身章节列表 + `anchor_index`（`block_id` → 页码/章节/bbox/文本预览）；
3. **填写笔记**（模型，只花在判读）：论文卡片 9 字段、逐节 `purpose/method/results/conclusion`、知识点清单，每条带 `anchor`；
4. **校验渲染**：`verify_notes.py` 检查字段/锚点/章节覆盖，`render_notes.py` 出 HTML 预览；
5. **交付**：`result.json`（含 `output_contract` 全部字段）+ `notes.json`/`notes.md`（可编辑）+ `notes_preview.html`（真实渲染预览）。

输入输出、字段字典（`templates/field_dictionary.md`）、锚点格式、异常处理与最小示例见 `SKILL.md` 与 `README.md`。脚本纯标准库实现（Pillow 仅渲染证据框，缺失自动降级）。

## 好效果

对比口径（与平台固定案例白板一致）：

- 相同论文、相同解析方式与预算下，「基础 Agent」vs「加载本 Skill 的 Agent」；
- 用脚本对真实产物机械判定得到可复算指标：**卡片字段填充率**（`filled / paper_card_fields_total`）、**锚点完整率**（`anchored / filled`）、**章节覆盖**（`sections_with_content / sections_total`）、**骨架章节数**（`sections`）、**锚点索引规模**（`anchor_index`）；
- 目标增益：笔记骨架与论文真实章节一致（结构对齐，`build_notes_skeleton.py` 用真实标题而非通用模板）、每条笔记可回原文（`anchor_index` 逐块映射）、字段统一可多篇并排比较、可编辑 JSON/Markdown + HTML 预览可直接复用。

实际三个固定案例的对照结果与得分**由评测平台运行生成**（本题为人工评审 `human_review_only`），本说明不预先填报任何测试成绩或运行日志。提交材料只含 Skill 及必要文本资源，不含正式案例答案、白板或预生成结果。

> GitHub 公开作品链接：本提交未附 `GITHUB_URL.txt`（暂无公开仓库），该项按 0 分计，其余评分项不受影响。
