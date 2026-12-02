# 字段字典（Field Dictionary）

`result.json` 必须首先满足案例原始 `output_contract`；本文档定义契约未规定时的推荐结构。若同名字段的类型冲突，以原契约为准。字段名使用英文，枚举值见 `vocab.json`，完整约束见 `schema.json`。

## 顶层字段

| 字段 | 类型 | 必需性 | 说明 |
|-|-|-|-|
| `case_id` | string | 必需 | 案例原始标识。 |
| `status` | enum | 必需 | `success` / `partial` / `failed` / `stuck` / `refused`。 |
| `status_reason` | string\|null | 非 success 必需 | 未完成原因、已完成范围和人工接管位置。 |
| `task` | enum\|null | 推荐 | `extract` / `verify` / `merge` / `answer` / `other`。 |
| `generated_at` | string\|null | 可选 | 实际生成时间，ISO8601。 |
| `answer` | 任意 JSON | 按契约 | 解析、翻译、问答等任务的实际答案；形态服从原契约。 |
| `sources` | array | 有证据时必需 | 全部材料的来源元数据。 |
| `evidence` | array | 按契约 | 通用答案的证据项；结构同纳米出版物证据项。 |
| `nanopublications` | array | 断言任务必需 | 原子断言及其证据、出处与出版信息。 |
| `issues` | array | 推荐 | 证据缺口、冲突、字段缺失等。 |
| `uncertainty` | array | 推荐 | 不确定项及其解决状态。 |
| `change_log` | array | 推荐 | 实际发生的处理与修改，不填虚构动作。 |

## sources[]（来源）

| 字段 | 类型 | 必需性 | 说明 |
|-|-|-|-|
| `id` | string | 必需 | 真实 DOI、arXiv、数据库 ID；无外部标识时使用实际材料路径或案例内稳定 ID。不得伪造。 |
| `type` | enum | 必需 | `source_types` 词表。 |
| `title` | string\|null | 必需 | 材料标题；未知为 `null`。 |
| `authors` | array | 推荐 | 实际作者；未知用空数组并记录缺失。 |
| `year` | integer\|null | 推荐 | 发表或发布年份。 |
| `venue` | string\|null | 可选 | 期刊、会议或平台。 |
| `doi` | string\|null | 可选 | 仅在材料明确给出时填写。 |
| `url` | string\|null | 可选 | 实际来源地址。 |
| `version` | string\|null | 推荐 | 预印本、数据集或材料版本。 |
| `path` | string\|null | 推荐 | 实际读取的文件路径。 |

## nanopublications[]

每项必需 `id`、`claim`、`evidence`、`method`（可 `null`）、`confidence`、`derived_from`、`confidence_basis`、`source_refs`；`confidence_rationale` 为推荐字段。兼容 `assertion`/`provenance`/`publication_info` 等别名（以原契约为准）。

### claim（主张）

| 字段 | 类型 | 必需性 | 说明 |
|-|-|-|-|
| `text` | string | 必需 | 一个可独立判真的命题；保留原极性与强度。 |
| `subject` | entity | 必需 | 主体。 |
| `predicate` | enum | 必需 | `predicates` 受控关系；无合适项用 `other`。 |
| `relation_note` | string\|null | `other` 时必需 | 对非标准关系的说明。 |
| `object` | entity | 必需 | 客体，可含数值与单位。 |
| `modality` | enum | 必需 | `factual` / `hypothesis` / `negative_result` / `recommendation` / `opinion`。 |
| `negation` | boolean | 必需 | 命题是否否定。 |
| `scope` | enum | 必需 | 证据环境，不要求所有论文都属于生物医学；未知用 `unspecified`。 |
| `conditions` | array\|null | 推荐 | 时间、剂量、物种、模型、样本量、人群等限定。 |
| `value_disagreement` | array\|null | 可选 | 多来源数值或措辞差异的各方原文。 |

### entity（主体或客体）

| 字段 | 类型 | 必需性 | 说明 |
|-|-|-|-|
| `label` | string | 必需 | 原文实体名称或规范化名称。 |
| `type` | enum | 可选 | `entity_types` 词表；未知时省略，不使用 `null`。 |
| `iri` | string\|null | 可选 | 材料明确给出的本体或数据库标识符。 |
| `value` | number\|string\|null | 可选 | 数值客体。 |
| `unit` | string\|null | 可选 | 原文单位。 |

### evidence[]（证据项）

每条断言可有多个证据项；不连续原文或不同来源必须分项。

| 字段 | 类型 | 必需性 | 说明 |
|-|-|-|-|
| `source_ref` | string | 必需 | 必须等于某个 `sources[].id`。 |
| `quote` | string | 必需 | 最短逐字原文，不翻译、不改写。 |
| `location` | object | 必需 | 原文位置。 |
| `location.page` | integer\|string\|null | 必需 | PDF 页码或材料页标；无页码材料可为 `null`，但需其他定位。 |
| `location.section` | string\|null | 推荐 | 节标题。 |
| `location.paragraph` | integer\|null | 可选 | 节内段序。 |
| `location.figure` | string\|null | 可选 | 图编号。 |
| `location.table` | string\|null | 可选 | 表编号。 |
| `location.equation` | string\|null | 可选 | 公式编号。 |
| `location.field` | string\|null | 可选 | JSON/表格等结构化字段路径。 |
| `location.note` | string\|null | 可选 | PDF 页码与印刷页码差异等说明。 |
| `type` | enum | 必需 | `direct` / `indirect` / `inferred`。 |
| `support` | enum | 必需 | `supports` / `contradicts` / `neutral`。 |
| `sufficiency` | enum | 必需 | `sufficient` / `partial` / `insufficient` / `not_assessed`。 |
| `method` | string\|null | 可选 | 产生该证据的实验/计算方法（如 qPCR、ELISA、DFT 泛函）；未报告为 `null`。 |
| `statistics` | object\|null | 可选 | 结构化统计量。 |
| `statistics.effect_size` | string\|number\|null | 可选 | 效应量（含单位或相对变化）。 |
| `statistics.p_value` | string\|null | 可选 | P 值。 |
| `statistics.confidence_interval` | string\|null | 可选 | 置信区间。 |
| `statistics.sample_size` | string\|null | 可选 | 样本量。 |

证据集合为空或没有任何达到 `partial` 的支持证据时，必须添加对应 `evidence_gap`。找不到支持证据不等于命题为假。

### method、derived_from 与 confidence（顶层，也兼容 provenance 嵌套）

| 字段 | 类型 | 必需性 | 说明 |
|-|-|-|-|
| `method` | string\|null | 必需（可 null） | 产生该结果或证据的实验/计算方法，如 qPCR、ELISA、DFT 泛函。 |
| `derived_from` | enum | 必需 | `primary_result` / `author_claim` / `computed` / `reviewed` / `reported`。 |
| `confidence` | number | 必需 | 0–1；结论强度＝主张—证据—来源对齐可靠性，按 `vocab.json` 的 `confidence_rubric` 取档，不是命题为真的概率。 |
| `confidence_basis` | enum | 必需 | `explicit` / `computed` / `inferred` / `assumed`。 |
| `confidence_rationale` | string\|null | 推荐 | 说明证据类型、充分度、冲突、OCR 等具体依据。 |
| `source_refs` | array | 必需 | 支撑该主张的全部来源 ID，至少一项。 |

### publication_info（兼容别名，推荐使用顶层 `source_refs`）

| 字段 | 类型 | 必需性 | 说明 |
|-|-|-|-|
| `source_refs` | array | 可选 | 与顶层 `source_refs` 同义；契约使用嵌套时照写。 |
| `attribution` | array\|null | 可选 | 作者或 ORCID 归属。 |
| `asserted_at` | string\|null | 可选 | 原文中的断言时间或位置说明。 |

## issues[]（问题）

必需字段：`id`、`type`、`severity`、`description`。`type` 使用 `issue_types`；`severity` 为 `critical` / `major` / `minor`。可选 `nanopublication_id` 必须指向已存在的断言；`suggested_action` 写补证或修复的最小动作。

## uncertainty[]（不确定项）

必需字段：`aspect`、`note`、`is_resolved`。`aspect` 为 `confidence` / `evidence` / `value` / `location` / `other`。可选 `nanopublication_id` 必须可解析。

## change_log[]（变更记录）

`action` 必需，`time` 与 `reason` 可选。只记录实际发生的操作；示意示例必须显式标注为示例。

## 使用边界

- 未知字段填 `null` 或空数组并记录原因，不用猜测值填充。
- 未报告、无法判断与材料冲突不得写成事实。
- 多来源结论必须保留各来源的证据与位置，不能只保留一个主引用。
- 定量断言的数值、单位、参照对象和不确定性与原文一致。
- 所有 ID 引用必须可解析，所有枚举值必须来自受控词表。
