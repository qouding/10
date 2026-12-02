---
name: nanopublication
description: 科研材料阅读与纳米出版物（Nanopublication）生成：把论文/报告结论拆成原子主张（claim），为每条绑定逐字证据、原文位置和真实来源，输出可机器读取的 JSON；适用于断言抽取、证据链核验、多来源合并与知识结构化。纯写作、润色等非结构化任务不用。
---

# 科研主张拆解与证据绑定

目标：把科研结论变成**可独立判真、可回溯原文、可机器读取**的原子主张（claim），而不是把整段摘要塞进一个字段。围绕四个问题：拆得细、对得上、追得回、读得懂。

## 核心方法（任何案例都先做这五步）

1. **读契约**：读 `/input/task.md` 和 `/input/case.json`，记下 `case_id`、材料路径和 `output_contract`。**契约的字段名、层级、类型一律照抄**；只有契约没规定的字段，才补充本技能建议的语义字段。
2. **读材料**：读实际文件，保留页码、段落、图、表、公式位置。图、表、公式里的结论要亲自查看对象，不只信正文转述。
3. **拆主张（claim）**：一个命题一条主张；复合句（并列、因果）拆开；保留否定极性、强度（事实/假设/负面结果/建议）、条件（剂量/时间/物种/样本量）、数值与单位。主体—关系—客体的方向要准确，可写入 claim 的 `subject`/`predicate`/`object` 子字段。
4. **绑证据（evidence）**：每条主张至少一条证据；`quote` 逐字摘录最短原文（不翻译、不改写）；记页码＋段落/图/表/公式；从正文/图/表抽取统计量（效应量、P 值、置信区间、样本量）；区分直接证据与间接推论；证据不足标 `insufficient` 并写清缺口和最小补证动作。
5. **记来源**：标题、作者、年份、DOI/版本逐项记录；未知留空或 `null`，不编造；多来源各保留证据与位置。

## 预算与进度

预算上限：64 次模型请求、900 秒、单次响应 16384 tokens（含推理）。按「读契约 → 读材料 → 拆主张 → 绑证据 → 写 result.json → 跑 validate.py 修复 ERROR」推进；先写可恢复的部分结果再补细节，不要反复读资源文件，也不要等穷尽所有细节后才第一次落盘。中断时保留已核验内容。

## 方法与置信度

- `method`：记录产生该结果或证据的实验/计算方法（如 qPCR、ELISA、DFT 泛函）；未报告写 `null`。
- `derived_from`：来源类型（`primary_result`/`author_claim`/`computed`/`reviewed`/`reported`），必填。
- `confidence`：按「证据是否直接 ＋ 是否充分 ＋ 是否冲突 ＋ 是否 OCR 不确定」取档，并写一句依据。它表示**主张—证据—来源的对齐可靠性（结论强度）**，不是命题为真的概率，也不替代 P 值。
- `confidence_basis`：依据类型（`explicit`/`computed`/`inferred`/`assumed`），必填；无明确依据时写 `assumed` 并在 `confidence_rationale` 说明。
- `source_refs`：支撑该主张的全部来源 ID，至少一项。

## 输出格式速览（目标形状；实体/数值/来源均为示例，不得照抄）

```json
{
  "case_id": "原案例 id",
  "status": "success",
  "sources": [{"id": "真实来源 id", "type": "journal_article", "title": "…", "authors": ["…"], "year": 2024, "doi": null}],
  "nanopublications": [
    {
      "id": "np-0001",
      "claim": {
        "text": "蛋白 X 抑制 Y 通路",
        "subject": {"label": "蛋白 X", "type": "protein"},
        "predicate": "inhibits",
        "object": {"label": "Y 通路", "type": "pathway"},
        "negation": false, "modality": "factual", "scope": "in_vitro", "conditions": ["1 μM"]
      },
      "evidence": [{
        "source_ref": "真实来源 id",
        "quote": "逐字原文片段（不翻译不改写）",
        "location": {"page": 3, "section": "Results", "figure": "Figure 2A"},
        "statistics": {"effect_size": "42% of control", "p_value": null, "confidence_interval": null, "sample_size": "n=3"},
        "type": "direct", "support": "supports", "sufficiency": "sufficient"
      }],
      "method": "dual-luciferase reporter assay",
      "derived_from": "primary_result",
      "confidence": 0.9, "confidence_basis": "explicit",
      "confidence_rationale": "直接、充分证据，定位明确",
      "source_refs": ["真实来源 id"]
    }
  ],
  "issues": [], "uncertainty": [], "change_log": []
}
```

这是目标形状，不是预制答案；`claim` 文本、实体、数值、来源都必须来自当前案例的实际材料，契约字段名不同时照契约改。

## 三种场景速查

- **声明式结果打包（extract）**：拆主张 ＋ 绑证据（含图表与统计）＋ 记方法 ＋ 记结论强度。输出 `nanopublications[]` 的 `claim`/`evidence`（含 `statistics`）/`method`/`confidence`；定量结果保留数值、单位、参照组与不确定性。
- **证据链缺口标注（verify）**：逐条判断支持/矛盾/证据不足。用 `evidence[].support` + `sufficiency` 给裁决；充分矛盾证据是「反驳成立」，记 `contradicts`＋`conflict`，不要写成「证据不足」。用 `issues[]`（`evidence_gap` 等类型）标出统计缺失、图表缺失、过宽主张，`suggested_action` 写补证所需的最小实验。找不到证据 ≠ 命题为假。
- **多来源合并与去重（merge）**：主体/关系/客体/极性/作用域一致才合并。输出一条合并主张，`evidence[]` 各来源各保留一条，`claim.value_disagreement` 保留数值差异，`issues[]`（`conflict`）标注差异原因。不静默平均、不删离群来源。

## 输出

写 `/app/output/result.json`。纳米出版物字段为 `claim`（主张）、`evidence`（证据，含图表与统计）、`method`（方法）、`derived_from`（来源类型）、`confidence`（结论强度）、`confidence_basis`（依据类型）、`source_refs`（来源），再加 `case_id`、`status`（`success`/`partial`/`failed`/`stuck`/`refused`）、来源、不确定项与变更记录。**契约规定的字段一律照写**，契约没规定才用上述字段。尽早写部分结果，中断保留进度。诚实标注「未报告 / 无法判断 / 材料缺失」。

若案例是翻译、问答或解析而非主张提取（answer）：按契约逐问作答，为关键答案附原文证据，不强行拆三元组。

## 异常与诚实状态

- 扫描版无文本层 → 渲染页面 OCR，标 `ocr_uncertainty`，关键数值回查页面图像。
- 原文无法访问/文件缺失 → 记 `material_unavailable`，说明已尝试的方法和人工接管位置。
- 证据跨图/表/公式 → 查看对应对象并记 `location`（figure/table/equation），不只信正文转述。
- 断言找不到支撑片段 → 保留断言并标 `insufficient` + `evidence_gap`，不把「无证据」写成「命题为假」。
- 断言与证据冲突 → 保留双方来源并标 `conflict`，不改写成一致。
- 契约字段缺失或含义不明 → 填 `null` 并记 `field_missing`，不编造。

## 交付前质量门（写 result.json 前逐条自查）

1. **契约**：`case_id` 与输入一致；`output_contract` 声明的每个字段、层级、类型都在结果里且类型正确。
2. **原子性**：每条 `claim` 只含一个可独立判真的命题；并列、因果、比较句已拆开，不把整段摘要塞进一条。
3. **证据**：每条主张至少一条 `evidence`；`quote` 逐字、不翻译不改写；`location` 可回溯到原文；`source_ref` 能解析到 `sources`。
4. **统计**：定量主张保留数值、单位、参照组；效应量/置信区间/P 值/样本量按原文填，未报告为 `null`。
5. **来源**：标题/作者/年份/DOI 逐项填，未知为 `null`，不编造。
6. **置信度**：`confidence`、`confidence_basis`、`confidence_rationale` 齐备且自洽；「不显著」≠「无效应」，「未报告」≠事实。
7. **诚实**：证据不足→`insufficient`＋`evidence_gap`；冲突→`conflict`；材料缺失→`material_unavailable`；找不到证据≠命题为假。
8. **机器可读**：纯 JSON，无注释、尾随逗号、代码围栏；枚举值来自 `vocab.json`；ID 全部可解析。

## 资源（写完后按需使用）

- `vocab.json`：关系、模态、证据类型等受控词表；关系无合适项用 `other` 并说明。
- `schema.json`：契约缺失时的最小结构化 Schema，含 `claim`（`subject`/`predicate`/`object`）、`evidence`、`method`、`confidence`、`derived_from`、`confidence_basis`、`source_refs` 语义。
- `fields.md`：字段字典与使用边界。
- `scripts/validate.py`：**交付前必须运行的自检**。命令 `python3 /skills/weekly-skill/scripts/validate.py /app/output/result.json --contract /input/case.json --contract /input/task.md`；extract/verify/merge 场景追加 `--require-nanopublications`，answer 场景不加。修复全部 ERROR 后重跑一次确认 0 ERROR；WARNING 逐条人工判断，能解释的保留并记录原因。
- `examples/`：`example_result.json`（20 条合成断言）与 `real_example.json`（真实论文摘要走查，DOI 10.2337/dc11-1465），仅演示结构与流程，非正式案例答案。
