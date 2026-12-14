# 笔记字段字典（notes.json 统一字段）

本字典说明「论文卡片 / 章节总结 / 知识点」每个字段该填什么、锚点粒度与可否机器判定。

## 锚点格式

- 首选 `block_id`（如 `b001c0000`），可由 `skeleton.anchor_index` 解析回 `页码 + 章节 + bbox + 文本预览`；
- 也可用 `page:N`（页码）或 `bbox:x0,y0,x1,y1`；
- 无法定位时 `anchor=null` 并写 `unavailable` 原因，不得把「找不到出处」写成事实。

## paper_card（论文卡片）

| 字段 | 填什么 | 机器/人工 |
| - | - | - |
| title | 论文标题（原文） | 可机器（首块） |
| authors | 作者列表 | 可机器（首块） |
| affiliation | 单位 | 需人工确认 |
| research_question | 研究问题/目标 | 人工 |
| data | 数据/样本/实验材料 | 人工 |
| methods | 方法条件（含让结论成立的前提） | 人工 |
| main_findings | 主要发现（数值带单位） | 人工 |
| limitations | 局限与适用边界 | 人工 |
| contribution | 贡献 | 人工 |

## sections（章节总结，对齐论文自身章节）

| 字段 | 填什么 |
| - | - |
| title / number / page | 章节标题、编号、起始页（机器） |
| purpose | 本节目的 |
| method | 本节方法（如有） |
| results | 本节结果（如有） |
| conclusion | 本节结论/承接关系 |
| anchor / block_id | 回到原文 |

## knowledge_points（知识点）

| 字段 | 填什么 |
| - | - |
| term | 术语/变量/方法/结论条目，统一缩写与同义表述 |
| definition / note | 条目内容 |
| anchor / page | 回到原文 |
| kind | concept / variable / method / finding（可选） |

## 诚实边界

- 未报告 → `value=null` + `unavailable`；
- 无法判断 → 写 `undetermined`，不写成事实；
- 材料冲突 → 在 `uncertainty` 记录两处原文与矛盾点。
