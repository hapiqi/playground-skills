# Nanopublication 字段字典（np.json 统一字段）

本字典说明断言、证据、来源元数据与序列化形态，保证「拆得细/对得上/追得回/读得懂」。

## 一条断言（assertions[]）

| 字段 | 填什么 | 机器/人工 |
| - | - | - |
| subject | 断言主体（实体/量/方法） | 人工 |
| predicate | 关系类型，取自 `predicate_vocab.json`（如 `np:measures`） | 人工 |
| object | 断言宾语（数值带单位/实体） | 人工 |
| condition | 让断言成立的范围/条件（温度、截断、样本量） | 人工 |
| modality | fact（原文事实）/ claim（原文主张）/ inference（推断） | 人工 |
| evidence.quote | 最小充分证据片段（原文短句） | 可机器（取自锚点文本） |
| evidence.anchor | `block_id` 或 `page:N` 或 `bbox:x0,y0,x1,y1` | 机器 |
| evidence.page | 页码 | 机器 |
| evidence_type | direct（直接支撑）/ indirect（间接推论） | 人工 |

## 来源元数据（source）

| 字段 | 填什么 | 机器/人工 |
| - | - | - |
| paper_title | 论文标题 | 可机器（首块） |
| authors | 作者列表 | 可机器（次块） |
| year | 年份 | 可机器（正则） |
| doi | DOI（如 10.xxxx/...） | 可机器（正则） |
| version | 版本/来源标识 | 人工 |

## 关系类型受控词表

见 `templates/predicate_vocab.json`。predicate 必须是词表内的 id 或其 IRI（如 `np:measures`）。词表含：measures / has_value / uses_method / compares_to / correlates_with / affects / contains / located_in / defined_as / reports。

## 导出形态

- `nanopubs.jsonld`：JSON-LD（`@context` + `@graph`，subject/predicate/object 三元组 + 证据/来源注解）；
- `nanopubs.trig`：Trig（每条断言 = assertion/provenance/pubinfo 三个命名图）。

## 诚实边界

- 找不到支撑片段 → `evidence.quote` 留空 + `evidence_type=indirect` + 说明，不编证据；
- 原文未报告 → `object` 留空 + `modality` 标注，不写成事实；
- 主体混淆/关系方向存疑 → 列入 `uncertainty`，不默认通过。
