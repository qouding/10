#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验科研阅读 result.json；仅依赖 Python 标准库。

用法：
  python3 validate.py RESULT.json [--contract CASE_OR_TASK]...
          [--require-nanopublications] [--strict]

退出码：0=无 ERROR；1=存在 ERROR（--strict 时 WARNING 也算失败）；2=用法错误。
--contract 可重复，支持 JSON 文件或含 JSON 代码块的 task.md。
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONJUNCTION = re.compile(
    r"(并且|同时|而且|以及|随后|进而|从而|因此|于是|，而|；|, and | as well as |;| meanwhile | thereby | therefore )"
)
CONTRACT_META = {
    "title", "description", "version", "type", "required", "properties",
    "fields", "additionalProperties", "$schema", "$id"
}
CASE_ID_RE = re.compile(r'case_id["\']?\s*[:=]\s*["\']?([A-Za-z0-9_.\-]+)')


def load_json(path):
    def invalid(value):
        raise ValueError(f"非标准 JSON 常量 {value}")
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle, parse_constant=invalid)


def find_contract(value, depth=0):
    """递归定位 output_contract，限制深度避免无关遍历。"""
    if depth > 8:
        return None
    if isinstance(value, dict):
        for key in ("output_contract", "outputContract"):
            if key in value:
                return value[key]
        for child in value.values():
            found = find_contract(child, depth + 1)
            if found is not None:
                return found
    elif isinstance(value, list):
        for child in value:
            found = find_contract(child, depth + 1)
            if found is not None:
                return found
    return None


def read_contract(path):
    """返回 (output_contract, case_id, 错误信息)；文件无契约时返回 (None, None, None)。"""
    if not os.path.isfile(path):
        return None, None, f"契约文件不存在: {path}"
    try:
        if path.lower().endswith(".json"):
            value = load_json(path)
            return find_contract(value), value.get("case_id"), None
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
        case_id = None
        match = CASE_ID_RE.search(text)
        if match:
            case_id = match.group(1)
        for block in re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S | re.I):
            try:
                value = json.loads(block)
            except json.JSONDecodeError:
                continue
            contract = find_contract(value)
            if contract is not None:
                if case_id is None:
                    case_id = value.get("case_id")
                return contract, case_id, None
        return None, case_id, None
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
        return None, None, f"无法读取契约 {path}: {exc}"


def contract_fields(contract):
    """提取契约声明的字段；点号表示嵌套路径。"""
    if contract is None:
        return []
    if isinstance(contract, list):
        result = []
        for item in contract:
            if isinstance(item, str):
                result.append(item)
            elif isinstance(item, dict):
                name = item.get("name", item.get("key", item.get("id")))
                if isinstance(name, str):
                    result.append(name)
        return sorted(set(result))
    if not isinstance(contract, dict):
        return []
    if "fields" in contract:
        return contract_fields(contract["fields"])
    if isinstance(contract.get("properties"), dict):
        # 本题要求保留全部原始 output_contract 字段，而不只保留 required。
        return sorted(contract["properties"])
    if isinstance(contract.get("required"), list) and len(contract) <= len(CONTRACT_META):
        return sorted(str(x) for x in contract["required"])
    return sorted(k for k in contract if k not in CONTRACT_META)


def path_present(data, dotted):
    current = data
    for part in dotted.split("."):
        if not isinstance(current, dict) or part not in current:
            return False
        current = current[part]
    return True


def get_path(data, dotted):
    current = data
    for part in dotted.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def contract_field_types(contract):
    """提取可识别的基本类型声明 {字段名: 类型名}；无法识别或复杂类型跳过。"""
    if not isinstance(contract, dict):
        return {}
    props = contract.get("properties", contract)
    result = {}
    if isinstance(props, dict):
        for name, spec in props.items():
            if isinstance(spec, str):
                result[name] = spec
            elif isinstance(spec, dict) and isinstance(spec.get("type"), str):
                result[name] = spec["type"]
    return result


def type_matches(value, type_name):
    if type_name == "null":
        return value is None
    if type_name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if type_name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if type_name == "boolean":
        return isinstance(value, bool)
    if type_name == "string":
        return isinstance(value, str)
    if type_name == "array":
        return isinstance(value, list)
    if type_name == "object":
        return isinstance(value, dict)
    return True  # 未知类型跳过，避免误报


def entity_label(assertion, side):
    entity = assertion.get(side)
    if not isinstance(entity, dict):
        return None
    label = entity.get("label")
    return label if isinstance(label, (str, int, float)) and not isinstance(label, bool) else None


class Report:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def error(self, message):
        self.errors.append(message)
        print(f"ERROR: {message}")

    def warn(self, message):
        self.warnings.append(message)
        print(f"WARNING: {message}")


def enum_values(vocab, key):
    return {item["id"] for item in vocab.get(key, []) if isinstance(item, dict)}


STAT_KEYS = {"effect_size", "p_value", "confidence_interval", "sample_size"}


def check_evidence_extras(item, tag, report):
    method = item.get("method")
    if method is not None and not isinstance(method, str):
        report.error(f"{tag}.method 必须是字符串或 null")
    stats = item.get("statistics")
    if stats is None:
        return
    if not isinstance(stats, dict):
        report.error(f"{tag}.statistics 必须是对象或 null")
        return
    for key in stats:
        if key not in STAT_KEYS:
            report.warn(f"{tag}.statistics 含未知键: {key}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result")
    parser.add_argument("--contract", action="append", default=[])
    parser.add_argument("--require-nanopublications", action="store_true")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    report = Report()

    try:
        vocab = load_json(os.path.join(ROOT, "vocab.json"))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: 无法读取 vocab.json: {exc}")
        return 1
    try:
        data = load_json(args.result)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: 无法解析结果文件: {exc}")
        return 1
    if not isinstance(data, dict):
        report.error("顶层必须是 JSON 对象")
        return finish(report, args.strict)

    # 原输出契约优先。
    declared = set()
    declared_types = {}
    expected_case_ids = set()
    for path in args.contract:
        contract, case_id, problem = read_contract(path)
        if problem:
            report.error(problem)
        elif contract is None:
            report.warn(f"{path} 中未找到 output_contract")
        else:
            fields = contract_fields(contract)
            if not fields:
                report.warn(f"{path} 的 output_contract 未解析出字段，请人工核对")
            declared.update(fields)
            declared_types.update(contract_field_types(contract))
        if isinstance(case_id, str) and case_id:
            expected_case_ids.add(case_id)
    for field in sorted(declared):
        if not path_present(data, field):
            report.error(f"缺少 output_contract 字段: {field}")
        elif field in declared_types:
            actual = get_path(data, field)
            if not type_matches(actual, declared_types[field]):
                report.error(f"字段 {field} 类型不符: 期望 {declared_types[field]}, 实际 {type(actual).__name__}")

    for key in ("case_id", "status"):
        if key not in data:
            report.error(f"缺少顶层字段 {key}")
    if "case_id" in data and (not isinstance(data["case_id"], str) or not data["case_id"]):
        report.error("case_id 必须是非空字符串")
    elif "case_id" in data and expected_case_ids and data["case_id"] not in expected_case_ids:
        report.error(f"case_id 与输入案例不一致: {data['case_id']!r}，期望 {sorted(expected_case_ids)}")
    statuses = enum_values(vocab, "status")
    if data.get("status") not in statuses:
        report.error(f"status 非法: {data.get('status')!r}")
    if data.get("status") in {"partial", "failed", "stuck", "refused"} and not data.get("status_reason"):
        report.error("非 success 状态必须提供 status_reason")
    if data.get("task") is not None and data.get("task") not in enum_values(vocab, "task_modes"):
        report.error(f"task 非法: {data.get('task')!r}")

    # 来源元数据。
    sources = data.get("sources", [])
    source_ids = set()
    if not isinstance(sources, list):
        report.error("sources 必须是数组")
        sources = []
    for index, source in enumerate(sources):
        tag = f"sources[{index}]"
        if not isinstance(source, dict):
            report.error(f"{tag} 必须是对象")
            continue
        for key in ("id", "type", "title"):
            if key not in source:
                report.error(f"{tag} 缺少 {key}")
        sid = source.get("id")
        if not isinstance(sid, str) or not sid:
            report.error(f"{tag}.id 必须是非空字符串")
        elif sid in source_ids:
            report.error(f"来源 id 重复: {sid}")
        else:
            source_ids.add(sid)
        if source.get("type") not in enum_values(vocab, "source_types"):
            report.error(f"{tag}.type 非法: {source.get('type')!r}")

    # answer 模式的顶层证据。
    generic_evidence = data.get("evidence", [])
    if not isinstance(generic_evidence, list):
        report.error("顶层 evidence 必须是数组")
        generic_evidence = []
    for index, item in enumerate(generic_evidence):
        tag = f"evidence[{index}]"
        if not isinstance(item, dict):
            report.error(f"{tag} 必须是对象")
            continue
        for key in ("source_ref", "quote", "location", "type", "support", "sufficiency"):
            if key not in item:
                report.error(f"{tag} 缺少 {key}")
        if item.get("source_ref") not in source_ids:
            report.error(f"{tag}.source_ref 无法解析: {item.get('source_ref')!r}")
        if not isinstance(item.get("quote"), str) or not item["quote"].strip():
            report.error(f"{tag}.quote 必须是非空逐字引文")
        location = item.get("location")
        if not isinstance(location, dict) or "page" not in location:
            report.error(f"{tag}.location 必须含 page 字段")
        if item.get("type") not in enum_values(vocab, "evidence_types"):
            report.error(f"{tag}.type 非法")
        if item.get("support") not in enum_values(vocab, "evidence_support"):
            report.error(f"{tag}.support 非法")
        if item.get("sufficiency") not in enum_values(vocab, "sufficiency"):
            report.error(f"{tag}.sufficiency 非法")
        check_evidence_extras(item, tag, report)

    nps_present = "nanopublications" in data
    nps = data.get("nanopublications", [])
    if args.require_nanopublications and not nps_present:
        report.error("断言任务缺少 nanopublications")
    if (nps_present or args.require_nanopublications) and "sources" not in data:
        report.error("纳米出版物结果缺少 sources")
    if not isinstance(nps, list):
        report.error("nanopublications 必须是数组")
        nps = []
    if args.require_nanopublications and not nps:
        report.error("nanopublications 不能为空")

    np_ids = set()
    seen_claims = {}
    insufficient_ids = set()
    contradicting_ids = set()
    assumed_ids = set()
    for index, nanopub in enumerate(nps):
        tag = f"nanopublications[{index}]"
        if not isinstance(nanopub, dict):
            report.error(f"{tag} 必须是对象")
            continue
        # 兼容两种结构：claim/assertion，以及 method/confidence/source_refs 顶层或嵌套
        if "claim" in nanopub and "assertion" not in nanopub:
            nanopub["assertion"] = nanopub["claim"]
        if "provenance" not in nanopub:
            prov = {}
            for k in ("method", "derived_from", "confidence", "confidence_basis", "confidence_rationale"):
                if k in nanopub:
                    prov[k] = nanopub[k]
            nanopub["provenance"] = prov
        if "publication_info" not in nanopub:
            nanopub["publication_info"] = {"source_refs": nanopub.get("source_refs", [])}
        for key in ("id", "assertion", "evidence", "provenance", "publication_info"):
            if key not in nanopub:
                report.error(f"{tag} 缺少 {key}")
        npid = nanopub.get("id")
        if not isinstance(npid, str) or not npid:
            report.error(f"{tag}.id 必须是非空字符串")
            npid = tag
        elif npid in np_ids:
            report.error(f"纳米出版物 id 重复: {npid}")
        np_ids.add(npid)

        assertion = nanopub.get("assertion")
        if not isinstance(assertion, dict):
            report.error(f"{tag}.assertion 必须是对象")
            assertion = {}
        for key in ("text", "subject", "predicate", "object", "modality", "negation", "scope"):
            if key not in assertion:
                report.error(f"{tag}.assertion 缺少 {key}")
        text = assertion.get("text")
        if not isinstance(text, str) or not text.strip():
            report.error(f"{tag}.assertion.text 必须是非空字符串")
        elif CONJUNCTION.search(text):
            report.warn(f"{npid} 断言疑似含多个命题，请人工复核: {text[:80]!r}")
        if assertion.get("predicate") not in enum_values(vocab, "predicates"):
            report.error(f"{npid}.predicate 非法: {assertion.get('predicate')!r}")
        if assertion.get("predicate") == "other" and not assertion.get("relation_note"):
            report.error(f"{npid} 使用 other 关系但缺少 relation_note")
        if assertion.get("modality") not in enum_values(vocab, "modalities"):
            report.error(f"{npid}.modality 非法")
        if assertion.get("scope") not in enum_values(vocab, "scopes"):
            report.error(f"{npid}.scope 非法")
        if not isinstance(assertion.get("negation"), bool):
            report.error(f"{npid}.negation 必须是布尔值")
        for side in ("subject", "object"):
            entity = assertion.get(side)
            if not isinstance(entity, dict) or not entity.get("label"):
                report.error(f"{npid}.{side}.label 必须非空")
            elif "type" in entity and entity.get("type") not in enum_values(vocab, "entity_types"):
                report.error(f"{npid}.{side}.type 非法")

        evidence = nanopub.get("evidence")
        if not isinstance(evidence, list):
            report.error(f"{npid}.evidence 必须是数组")
            evidence = []
        if not evidence:
            insufficient_ids.add(npid)
            report.warn(f"{npid} 无证据项，必须有 evidence_gap")
        adequate_support = False
        adequate_contradiction = False
        has_support = False
        has_contradiction = False
        for eindex, item in enumerate(evidence):
            etag = f"{npid}.evidence[{eindex}]"
            if not isinstance(item, dict):
                report.error(f"{etag} 必须是对象")
                continue
            for key in ("source_ref", "quote", "location", "type", "support", "sufficiency"):
                if key not in item:
                    report.error(f"{etag} 缺少 {key}")
            if item.get("source_ref") not in source_ids:
                report.error(f"{etag}.source_ref 无法解析: {item.get('source_ref')!r}")
            if not isinstance(item.get("quote"), str) or not item["quote"].strip():
                report.error(f"{etag}.quote 必须是非空逐字引文")
            location = item.get("location")
            if not isinstance(location, dict) or "page" not in location:
                report.error(f"{etag}.location 必须含 page 字段")
            elif location.get("page") is None and not any(location.get(k) for k in ("section", "figure", "table", "equation", "field")):
                report.warn(f"{etag} 缺少可用的原文定位")
            if item.get("type") not in enum_values(vocab, "evidence_types"):
                report.error(f"{etag}.type 非法")
            if item.get("support") not in enum_values(vocab, "evidence_support"):
                report.error(f"{etag}.support 非法")
            if item.get("sufficiency") not in enum_values(vocab, "sufficiency"):
                report.error(f"{etag}.sufficiency 非法")
            check_evidence_extras(item, etag, report)
            if item.get("support") == "supports":
                has_support = True
                if item.get("sufficiency") in {"sufficient", "partial"}:
                    adequate_support = True
            elif item.get("support") == "contradicts":
                has_contradiction = True
                if item.get("sufficiency") in {"sufficient", "partial"}:
                    adequate_contradiction = True
        if evidence and not adequate_support and not adequate_contradiction:
            insufficient_ids.add(npid)
        if has_support and has_contradiction:
            contradicting_ids.add(npid)

        provenance = nanopub.get("provenance")
        if not isinstance(provenance, dict):
            report.error(f"{npid}.provenance 必须是对象")
            provenance = {}
        for key in ("method", "derived_from", "confidence", "confidence_basis"):
            if key not in provenance:
                report.error(f"{npid}.provenance 缺少 {key}")
        if provenance.get("method") is not None and not isinstance(provenance.get("method"), str):
            report.error(f"{npid}.method 必须是字符串或 null")
        if provenance.get("derived_from") not in enum_values(vocab, "derived_from"):
            report.error(f"{npid}.derived_from 非法")
        confidence = provenance.get("confidence")
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
            report.error(f"{npid}.confidence 必须在 [0,1]")
        if provenance.get("confidence_basis") not in enum_values(vocab, "confidence_basis"):
            report.error(f"{npid}.confidence_basis 非法")
        if provenance.get("confidence_basis") == "assumed":
            assumed_ids.add(npid)
        if not provenance.get("confidence_rationale"):
            report.warn(f"{npid} 缺少 confidence_rationale")

        publication = nanopub.get("publication_info")
        if not isinstance(publication, dict):
            report.error(f"{npid}.publication_info 必须是对象")
            publication = {}
        refs = publication.get("source_refs")
        if not isinstance(refs, list) or not refs:
            report.error(f"{npid}.publication_info.source_refs 必须是非空数组")
            refs = []
        for ref in refs:
            if ref not in source_ids:
                report.error(f"{npid} 引用了未知来源: {ref!r}")

        claim_key = (
            entity_label(assertion, "subject"), assertion.get("predicate"),
            entity_label(assertion, "object"), assertion.get("scope"),
            assertion.get("negation"),
            tuple(assertion.get("conditions") or []),
        )
        if claim_key in seen_claims:
            report.warn(f"{npid} 与 {seen_claims[claim_key]} 疑似重复，请确认条件是否不同")
        else:
            seen_claims[claim_key] = npid

    issues = data.get("issues", [])
    if not isinstance(issues, list):
        report.error("issues 必须是数组")
        issues = []
    issue_ids = set()
    gap_ids, conflict_ids = set(), set()
    for index, issue in enumerate(issues):
        tag = f"issues[{index}]"
        if not isinstance(issue, dict):
            report.error(f"{tag} 必须是对象")
            continue
        for key in ("id", "type", "severity", "description"):
            if key not in issue:
                report.error(f"{tag} 缺少 {key}")
        iid = issue.get("id")
        if not isinstance(iid, str) or not iid:
            report.error(f"{tag}.id 必须是非空字符串")
        elif iid in issue_ids:
            report.error(f"issue id 重复: {iid}")
        else:
            issue_ids.add(iid)
        if issue.get("type") not in enum_values(vocab, "issue_types"):
            report.error(f"{tag}.type 非法")
        if issue.get("severity") not in enum_values(vocab, "issue_severities"):
            report.error(f"{tag}.severity 非法")
        if not issue.get("description"):
            report.error(f"{tag}.description 必须非空")
        ref = issue.get("nanopublication_id")
        if ref is not None and ref not in np_ids:
            report.error(f"{tag} 引用了未知纳米出版物: {ref}")
        if issue.get("type") == "evidence_gap":
            gap_ids.add(ref)
        if issue.get("type") == "conflict":
            conflict_ids.add(ref)

    for npid in sorted(insufficient_ids - gap_ids):
        report.warn(f"{npid} 证据不足但缺少 evidence_gap")
    for npid in sorted(contradicting_ids - conflict_ids):
        report.warn(f"{npid} 存在矛盾证据但缺少 conflict issue")

    uncertainties = data.get("uncertainty", [])
    if not isinstance(uncertainties, list):
        report.error("uncertainty 必须是数组")
        uncertainties = []
    uncertainty_ids = set()
    for index, item in enumerate(uncertainties):
        if not isinstance(item, dict):
            report.error(f"uncertainty[{index}] 必须是对象")
            continue
        for key in ("aspect", "note", "is_resolved"):
            if key not in item:
                report.error(f"uncertainty[{index}] 缺少 {key}")
        if item.get("aspect") not in {"confidence", "evidence", "value", "location", "other"}:
            report.error(f"uncertainty[{index}].aspect 非法")
        if not isinstance(item.get("is_resolved"), bool):
            report.error(f"uncertainty[{index}].is_resolved 必须是布尔值")
        ref = item.get("nanopublication_id")
        if ref is not None and ref not in np_ids:
            report.error(f"uncertainty[{index}] 引用了未知纳米出版物: {ref}")
        uncertainty_ids.add(ref)
    for npid in sorted(assumed_ids - uncertainty_ids):
        report.warn(f"{npid} confidence_basis=assumed 但缺少 uncertainty")

    if "change_log" in data and not isinstance(data["change_log"], list):
        report.error("change_log 必须是数组")
    return finish(report, args.strict)


def finish(report, strict):
    print("-" * 60)
    print(f"结果: {len(report.errors)} ERROR, {len(report.warnings)} WARNING")
    return 1 if report.errors or (strict and report.warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
