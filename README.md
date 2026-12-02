# Nanopublication：科研阅读、断言拆解与证据绑定

可被 Agent 加载的 Skill。面向科研材料解析、翻译、问答、提取与核验，重点把结论拆成原子主张，逐条绑定最小充分证据、原文位置和真实来源，并输出严格可解析的 JSON。纳米出版物结构与 Nanopublication 社区规范的 assertion / provenance / publication info 对齐：本技能的 JSON 用 `claim`（主张）、`evidence`（证据，含图表与统计）、`method`（方法）、`confidence`（结论强度）与 `source_refs`（来源）表达；本作品输出交换用 JSON，不伪造正式 nanopub URI。

## 文件与依赖

```text
SKILL.md                       技能本体：触发、任务路由、工作流、质量规则与异常处理
schema.json                    通用结果和 nanopublications 扩展的 JSON Schema
vocab.json                     受控词表与置信度分档
fields.md                      字段字典与使用边界
scripts/validate.py            契约、结构、词表、引用和证据缺口校验
examples/minimal_call.md       最小调用示例
examples/example_result.json   20 条合成断言示例，非正式案例答案
examples/real_example.json     真实论文摘要走查（DOI 10.2337/dc11-1465），非正式案例答案
```

运行校验脚本只需要 Python 3 标准库；技能没有第三方包依赖。PDF、OCR、渲染等使用运行环境按 `resources.yaml` 提供的工具，技能不假定额外安装软件。

## 安装与调用

1. 将本目录内容安装为 `/skills/weekly-skill`，保留 `SKILL.md` 在技能根目录。
2. Agent 通过 `skill({name: "nanopublication"})` 加载；`name` 为 kebab-case，`description` 给出触发范围和邻近非触发场景。
3. 读取 `/input/task.md`、`/input/case.json` 和实际材料，识别 `case_id`、任务范围及原始 `output_contract`。
4. 工作文件放 `/app/work`，实际结果放 `/app/output`。尽早写入可恢复的部分 `result.json`，完成后更新。
5. 最终结果必须保留原契约全部字段、层级与类型；契约未规定的部分才采用本技能推荐结构。

## 任务模式

- `extract`：一个命题一条断言，保留条件、极性、数值与作用域。
- `verify`：逐条判断支持、矛盾或证据不足，给出缺口与最小补证动作。
- `merge`：按主体、关系、客体、极性和作用域去重；各来源保留独立证据与定位，差异不静默平均。
- `answer`：完成实际解析、翻译、问答或结构化任务，关键答案附原文证据，不强行三元组化。

## 方法要点

1. **原子性判据**：一条断言只含一个关系和一个判真单位；并列结局、因果链分别成条。
2. **最小充分证据判据**：证据集合覆盖主体、关系方向、客体和关键条件；定量断言还须有数值、单位与比较对象。
3. **逐来源证据链**：每个证据项都有 `source_ref` 和 `location`，多来源不能由单一主引用替代；可另记录产生该证据的 `method`（实验/计算方法）和结构化 `statistics`（效应量、P 值、置信区间、样本量），未报告项为 `null`。
4. **对齐置信度**：按 `vocab.json` 固定档位记录断言—证据—来源对齐可靠性；不是命题为真的概率，不替代统计显著性。
5. **冲突与缺口显式化**：过宽、主体混淆、关系错误、来源缺失、OCR 不确定和多来源冲突均进入 `issues`，不静默改写。

## 差异化机制

以 `examples/real_example.json` 的真实论文摘要（Hirst 2012, DOI 10.2337/dc11-1465）演示输出形态：

- **断言粒度**：一条主张只含一个可独立判真的命题，复合结论拆成多条（单药 1.12% / 联合口服药 0.95% / 联合胰岛素 0.60%）。
- **证据对齐**：每条主张绑定逐字引文 + 页码/段落定位，不转述。
- **统计量**：结构化记录效应量、95% CI、样本量。
- **方法**：记录产生证据的实验/计算方法（如 meta-analysis of RCTs）。
- **置信度**：`confidence` + `confidence_basis` + 可复核依据。
- **可机器读取**：严格 JSON，经 `schema.json` + `validate.py` 校验。

本技能不替代语义判断（证据是否充分仍由模型按材料判断），而是把「拆得细、对得上、追得回、读得懂」变成可执行判据 + 可运行校验。相对基础 Agent 的实际质量与效率增益，由平台固定案例的对照运行验证，本文档不作未经运行的对照断言。

## 自检

在技能安装目录固定为 `/skills/weekly-skill` 时：

```bash
# 通用案例：检查原契约、状态与已有结构
python3 /skills/weekly-skill/scripts/validate.py /app/output/result.json \
  --contract /input/case.json --contract /input/task.md

# 断言案例：额外强制 sources 与 nanopublications
python3 /skills/weekly-skill/scripts/validate.py /app/output/result.json \
  --contract /input/case.json --contract /input/task.md --require-nanopublications
```

退出码：0 表示无 ERROR；1 表示存在 ERROR；2 表示命令用法错误。`--strict` 将 WARNING 也视为失败。校验器除字段存在性外，还会比对 `case_id` 与输入案例、校验契约声明的基本类型，并按「支持/矛盾/不足」三态判断证据充分性。WARNING 中「原子性」与「证据不足」属于启发式提示，需要人工判断，不能自动拆句。

## 适用范围与限制

- 语义抽取和证据是否充分由加载技能的模型依据实际材料判断；脚本只检查结构、契约、枚举、引用和可规则化的缺口。
- 示例使用合成实体和合成来源，仅演示字段用法；不得复制为正式案例答案。
- 词表未覆盖的关系使用 `other` 并解释，不为追求词表一致而误改关系方向。
- 扫描件 OCR、跨图表证据和材料缺失必须保留不确定性；找不到支持证据不等于证明命题为假。
- 技能不生成或宣称平台测评分数，不伪造运行日志、原生 trace、作者、DOI、页码或软件状态。

## 版本与维护

- 当前版本：`1.3.0`。变更原则：字段名与层级以案例 `output_contract` 为准；`vocab.json` 增删受控词时同步更新 `schema.json` 与 `fields.md`，并用 `scripts/validate.py` 全量回归示例。
- 词表演进：新关系、新证据类型、新实体类型先收集真实材料中的用例，再入词表；避免为套词表而误改关系方向（无合适项用 `other` 并说明）。
- 已知边界：语义抽取与证据充分性由加载技能的模型按实际材料判断，脚本只做可规则化的结构与引用校验；扫描件 OCR、跨图表证据与材料缺失需保留不确定性。

## 失败处理

文件不可读时记录 `material_unavailable`；契约字段无法判定时填 `null` 并记录 `field_missing`；证据不足时保留断言并添加 `evidence_gap`；证据冲突时保留双方来源并添加 `conflict`。最终状态只能反映实际完成度：完整且可复核才是 `success`，其余用 `partial`、`failed`、`stuck` 或 `refused` 并说明人工接管位置。
