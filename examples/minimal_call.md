# 最小调用示例

以下输入与输出均为**合成示例**，仅说明接口和流程，不是任何正式测试案例的结果。

## 输入

`/input/case.json`：

```json
{
  "case_id": "synthetic-demo",
  "material": "/input/synthetic.pdf",
  "output_contract": {
    "case_id": "string",
    "status": "string",
    "sources": "array",
    "nanopublications": "array",
    "issues": "array",
    "uncertainty": "array"
  }
}
```

`/input/task.md`：

```markdown
读取 /input/synthetic.pdf，把指定结论拆成原子断言，逐条绑定证据与原文位置，
输出 /app/output/result.json，保留 output_contract 的全部字段。
```

## 调用与自检

1. 加载 `skill({name: "nanopublication"})`。
2. 按 `SKILL.md` 的「核心方法」第 1–5 步读取实际文件、保存部分结果、拆解与绑定证据。
3. 运行：

```bash
python3 /skills/weekly-skill/scripts/validate.py /app/output/result.json \
  --contract /input/case.json --contract /input/task.md --require-nanopublications
```

## 示意输出

```json
{
  "case_id": "synthetic-demo",
  "status": "success",
  "task": "extract",
  "sources": [
    {
      "id": "synthetic:demo-source",
      "type": "journal_article",
      "title": "Synthetic demonstration only",
      "authors": [],
      "year": null,
      "doi": null,
      "version": "synthetic-v1",
      "path": "/input/synthetic.pdf"
    }
  ],
  "nanopublications": [
    {
      "id": "np-0001",
      "claim": {
        "text": "Protein X inhibits the Y pathway.",
        "subject": {"label": "protein X", "type": "protein"},
        "predicate": "inhibits",
        "object": {"label": "Y pathway", "type": "pathway"},
        "modality": "factual",
        "negation": false,
        "scope": "in_vitro",
        "conditions": ["synthetic condition"]
      },
      "evidence": [
        {
          "source_ref": "synthetic:demo-source",
          "quote": "Synthetic quote: protein X reduced Y-pathway activity to 42% of control.",
          "location": {"page": 3, "section": "Results", "paragraph": 2, "figure": "Figure 2A"},
          "method": "dual-luciferase reporter assay",
          "statistics": {"effect_size": "42% of control", "p_value": null, "confidence_interval": null, "sample_size": "n=3"},
          "type": "direct",
          "support": "supports",
          "sufficiency": "sufficient"
        }
      ],
      "method": "dual-luciferase reporter assay",
      "derived_from": "primary_result",
      "confidence": 0.9,
      "confidence_basis": "explicit",
      "confidence_rationale": "合成示例：直接、充分证据，定位明确；不表示命题为真的概率。",
      "source_refs": ["synthetic:demo-source"]
    }
  ],
  "issues": [],
  "uncertainty": [],
  "change_log": []
}
```

完整的 20 条合成断言见 `example_result.json`。
