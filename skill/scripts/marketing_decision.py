#!/usr/bin/env python3
"""Version-bound workflow for the independent spoken-marketing-decision skill."""
import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from hard_gate import evaluate_text, load_rules
from intake import prepare_packet

ROOT = Path(__file__).resolve().parents[2]
FIELDS = (
    "audience", "topic", "angle", "cover_main", "cover_sub", "hook_0_3",
    "bridge_3_8", "body", "calling", "comment",
)
MARKETING = {
    "CLICK": ("目标买方为何现在点开？封面和开场是否承诺同一个客户利益？",
              FIELDS[2:6]),
    "DELIVERY": ("3–8 秒是否新增决策信息？正文是否用原件兑现封面承诺并讲清边界？",
                 FIELDS[3:8]),
    "ACTION": ("收口是否符合本轮漏斗和入口？有承接时观众的一个动作与实际回报是否明确？",
               FIELDS[8:10]),
}
ROUTE_FILES = ("kernel", "tracks", "corpus", "platform-sop", "skill/scripts", "workbench/intake.js")
DEPENDENTS = {
    "angle": FIELDS[2:],
    "cover_main": ("cover_main", "cover_sub", "hook_0_3", "bridge_3_8"),
    "cover_sub": ("cover_sub", "hook_0_3", "bridge_3_8"),
    "hook_0_3": ("hook_0_3", "bridge_3_8"),
    "body": ("body", "bridge_3_8", "calling", "comment"),
    "calling": ("calling", "comment"),
}


class Hold(ValueError):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def fingerprint(value):
    return hashlib.sha256(encoded(value)).hexdigest()


def write(path, value):
    pending = path.with_suffix(".pending")
    pending.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    pending.replace(path)


@contextmanager
def locked(job):
    lock = job / ".workflow-lock"
    try:
        lock.mkdir()
    except FileExistsError as error:
        raise ValueError("此任务已有命令在运行。待其退出后重试。") from error
    try:
        yield
    finally:
        lock.rmdir()


def repo_commit():
    def git(*args):
        return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()

    require(not git("status", "--porcelain", "--untracked-files=all", "--", *ROUTE_FILES),
            "仓库的执行规则或脚本有未提交修改，请使用干净的已核验版本。")
    return git("rev-parse", "HEAD")


def verify_local_evidence(item, directory):
    local = (directory / item["local_file"]).resolve()
    require(local.is_relative_to(directory), "原件须位于本轮证据目录内。")
    require(local.is_file() and local.stat().st_size > 0, f"原件不存在或为空 {item['id']}")
    observed = hashlib.sha256(local.read_bytes()).hexdigest()
    require(observed == item.get("file_sha256"), f"原件内容与记录不符 {item['id']}")
    if item["kind"] == "text":
        require(item["excerpt"] in local.read_text(encoding="utf-8"),
                f"摘录无法在文本原件定位 {item['id']}")


def read_evidence(path, selected, mode):
    facts = load(path)
    items = facts.get("items", [])
    require(isinstance(items, list) and items, "提供原件、可定位的摘录和素材核验人。")
    ids = set()
    for item in items:
        keys = ("id", "reference", "locator", "excerpt", "verified_by", "authorization", "supports")
        require(all(nonblank(item.get(key)) for key in keys), "证据条目字段缺失。")
        require(item["id"] not in ids, "证据 ID 重复。")
        ids.add(item["id"])
        require(item["authorization"] in {"public", "redacted"}, "素材授权待确认。")
        require(mode != "production" or item.get("mode") == "observed",
                "正式任务要求记录实际查阅的证据。")
        require(item.get("kind") in {"text", "media", "account"}, "证据类型需为 text、media 或 account。")
        if item.get("local_file"):
            verify_local_evidence(item, Path(path).resolve().parent)
        else:
            url = urlsplit(item["reference"])
            require(url.scheme == "https" and bool(url.hostname) and not url.username,
                    f"证据应指向可核对的 HTTPS 原件或实际附件 {item['id']}")
    require(any(item["kind"] != "account" and item["reference"] == selected["source"]
                and item["authorization"] == selected["authorization"] for item in items),
            "事实卡原始来源或授权范围未在证据清单匹配。")
    if selected["cta_status"] == "confirmed":
        require(any(item["kind"] == "account" and item["reference"] == selected.get("cta_source")
                    and item.get("platform") == selected["platform"] and item.get("entry") == selected["cta"]
                    for item in items), "缺少同平台、同入口的账号后台凭证。")
    return items


def prepare(args):
    intake = prepare_packet(ROOT, args.task)
    if intake["status"] != "READY":
        raise Hold(intake["status"], json.dumps(intake["conflicts"] + intake["gaps"], ensure_ascii=False))
    require(nonblank(args.task_id), "任务 ID 不能为空。")
    try:
        items = read_evidence(args.evidence, intake["input"], args.mode)
    except ValueError as error:
        raise Hold("NEEDS_EVIDENCE", str(error)) from error
    selected = intake["input"]
    rule_path = ROOT / "platform-sop/q1_checklist.json"
    platform = load(ROOT / "kernel/intake-contract.json")["platforms"][selected["platform"]]
    sop = [row for row in load(rule_path)["items"] if row["platform"] == platform["label"]]
    require(sop, "无法找到目标平台的 SOP。")
    data = {"schema": "smd-job-v1", "task_id": args.task_id, "mode": args.mode,
            "commit": repo_commit(), "route": selected, "questions": intake["dynamic_6_questions"],
            "prompt": intake["prompt"], "evidence": items, "q1": sop,
            "evidence_directory": str(Path(args.evidence).resolve().parent),
            "platform_rules": load(ROOT / "platform-sop/three_platform_rules_2026.json")}
    if args.previous_job:
        prior = load(args.previous_job / "job.json")
        previous_round = latest(args.previous_job)
        require(previous_round and prior["task_id"] == args.task_id and prior["mode"] == args.mode,
                "补证或重路由须衔接原任务和模式。")
        previous = load(args.previous_job / f"assessment-{previous_round['number']}.json")
        require(previous["status"] in {"RETURN_TO_ROUTE", "NEEDS_EVIDENCE"}
                and previous["round_digest"] == fingerprint(previous_round), "原任务没有有效的补证或路由退回。")
        data["start_round"] = previous_round["number"] + 1
        data["previous_assessment"] = fingerprint(previous)
        if data["start_round"] > 2:
            raise Hold("NEEDS_HUMAN", "原任务的两轮改稿次数已用完。")
    args.job.mkdir(parents=True, exist_ok=True)
    with locked(args.job):
        require(not (args.job / "job.json").exists(), "此任务已建卡，请在原任务目录继续。")
        write(args.job / "job.json", data)
    print(json.dumps({"status": "EVIDENCE_RECORDED", "task_id": data["task_id"],
                      "commit": data["commit"], "job": str(args.job / "job.json")}, ensure_ascii=False))


def check_candidate(raw, job):
    require(all(nonblank(raw.get(field)) for field in FIELDS), "每个候选都需要完整十字段。")
    route = job["route"]
    require(raw["audience"] == route["audience"] and raw["topic"] == route["topic"],
            "候选变更了已锁定的受众或选题。")
    row = {"id": raw["id"], **{field: raw[field] for field in FIELDS}}
    hook = row["hook_0_3"]
    text = "\n".join(row[field] for field in ("audience", "topic", "angle", "bridge_3_8", "body", "comment"))
    audit = evaluate_text(text, route["format"], route["evidence"], row["cover_main"],
                          row["cover_sub"], load_rules(ROOT), hook, row["calling"], row["body"])
    trace = raw.get("trace", {})
    require(nonblank(trace.get("benefit")) and nonblank(trace.get("boundary")),
            "候选必须记录客户能带走的判断及边界。")
    refs = trace.get("proof", [])
    material = {item["id"]: item for item in job["evidence"] if item["kind"] != "account"}
    require(isinstance(refs, list) and refs, "候选正文缺少原件定位。")
    for ref in refs:
        item = material.get(ref.get("evidence_id"))
        field = ref.get("field")
        require(item and field in FIELDS and nonblank(ref.get("script_quote"))
                and ref["script_quote"] in row[field], "候选证据未匹配稿件逐字引文。")
    require(any(ref["field"] == "body" for ref in refs), "至少一条原件定位必须对应正文。")
    if route["cta_status"] == "confirmed":
        require(trace.get("entry") == route["cta"] and nonblank(trace.get("action"))
                and trace["action"] in row["calling"], "Calling 缺少锁定入口或单一动作原文。")
        if route["funnel"] == "G-L4":
            require(trace.get("action") == route.get("cta_action")
                    and trace.get("payoff") == route.get("cta_value")
                    and trace["payoff"] in row["calling"], "直接获客须兑现已锁定的即时回报。")
    else:
        require(not any(trace.get(key) for key in ("entry", "action", "payoff")),
                "当前路由未确认承接入口。")
    row["trace"] = trace
    return row, audit


def latest(job):
    rounds = sorted(job.glob("round-[012].json"))
    return load(rounds[-1]) if rounds else None


def check_revisions(args, old, rows, number):
    if old is None:
        return
    report = args.job / f"assessment-{number-1}.json"
    require(report.is_file(), "先记录上一轮失败原因，再进入返工。")
    record = load(report)
    if record["status"] != "REVISE":
        raise Hold(record["status"], "上一轮须补证、重路由或经人工裁决。")
    allowed = record["unlocked"]
    for row in rows:
        previous = old["candidates"][row["id"]]
        changed = [field for field in FIELDS if previous[field] != row[field]]
        require(set(changed) <= set(allowed.get(row["id"], [])), "改动越过上一轮质检指定的字段。")
        if not changed:
            require(previous["trace"] == row["trace"], "证据说明变化需要对应稿件改动。")
    require(any(old["candidates"][row["id"]] != row for row in rows), "返工未修改任何候选。")


def draft(args, job):
    old = latest(args.job)
    number = old["number"] + 1 if old else job.get("start_round", 0)
    if number > 2:
        raise Hold("NEEDS_HUMAN", "已用完两轮定向返工。")
    items = load(args.candidates)
    require(isinstance(items, list) and len(items) == 3
            and {raw.get("id") for raw in items} == {"A", "B", "C"}, "输入恰好三份 A/B/C 同题候选。")
    pairs = [check_candidate(raw, job) for raw in sorted(items, key=lambda row: row["id"])]
    rows = [p[0] for p in pairs]
    for values in ([row["angle"] for row in rows], [row["trace"]["benefit"] for row in rows]):
        require(len({re.sub(r"[\W_]+", "", v.casefold()) for v in values}) == 3,
                "三稿切入点及观众所得需要有实质差异。")
    check_revisions(args, old, rows, number)
    record = {"number": number, "job_digest": fingerprint(job),
              "candidates": {row["id"]: row for row in rows},
              "hard_checks": {row["id"]: audit for row, audit in pairs}}
    write(args.job / f"round-{number}.json", record)
    return {"status": "HARD_CHECKED", "round": number, "hard_checks": record["hard_checks"]}


def round_checked(args, job):
    current = latest(args.job)
    require(current and current["job_digest"] == fingerprint(job), "缺少与当前任务一致的候选硬查。")
    for key, row in current["candidates"].items():
        expected, audit = check_candidate(row, job)
        require(row == expected and audit == current["hard_checks"][key], "候选或硬查回执已变化，需重验。")
    return current


def review_packet(job, current, order):
    ids = sorted((key for key, audit in current["hard_checks"].items() if audit["verdict"] == "PASS"),
                 reverse=order == "reverse")
    packet = {"schema": "smd-review-request-v1", "task_id": job["task_id"], "order": order,
              "job_digest": fingerprint(job), "round_digest": fingerprint(current), "mode": job["mode"],
              "route": {k: job["route"].get(k) for k in (
                  "track", "audience", "topic", "viewer_task", "platform", "format", "funnel", "evidence",
                  "claim", "cta_status", "cta", "cta_action", "cta_value")},
              "evidence": [{k: item[k] for k in (
                  "id", "reference", "locator", "excerpt", "supports", "kind", "authorization")}
                  for item in job["evidence"]],
              "candidates": [{**{k: row[k] for k in ("id", *FIELDS)}, "proof": row["trace"]["proof"]}
                             for row in (current["candidates"][i] for i in ids)],
              "questions": job["questions"], "marketing": {k: v[0] for k, v in MARKETING.items()}}
    packet["digest"] = fingerprint(packet)
    return packet


def review_requests(args, job):
    current = round_checked(args, job)
    requests = [review_packet(job, current, order) for order in ("forward", "reverse")]
    if len(requests[0]["candidates"]) < 2:
        raise Hold("WAITING_FOR_COMPARISON", "至少两版硬查通过才能比选。单稿只供内部复核。")
    for packet in requests:
        write(args.job / f"review-{packet['order']}.json", packet)
    return {"status": "REVIEW_REQUESTED", "round": current["number"], "paths": [
        str(args.job / f"review-{p['order']}.json") for p in requests]}


def diagnostic_fields(code):
    if code in {"SUBTITLE_OVERLAP", "COVER_MAIN_TOO_LONG"}:
        return ("cover_main", "cover_sub")
    if code == "HOOK_DUPLICATED_IN_BODY":
        return ("hook_0_3", "body")
    if code == "CALLING_HOMEWORK_TRAP":
        return ("calling", "comment")
    return FIELDS[2:]


def validate_review(report, packet, current, job):
    expected = {item["id"]: item for item in packet["candidates"]}
    winner = report.get("winner")
    require(len(expected) >= 2 and winner in expected, "审稿胜者必须来自至少两份已通过硬查的稿件。")
    require(report.get("request_digest") == packet["digest"] and report.get("order") == packet["order"],
            "独审回执与本轮任务、稿件或顺序不符。")
    require(report.get("mode") == job["mode"], "测试回执不可进入正式任务。")
    require(nonblank(report.get("session")) and nonblank(report.get("origin")),
            "记录真实独立会话及回执来源。")
    require(type(report.get("angles_distinct")) is bool and nonblank(report.get("angle_reason")),
            "须独立说明入围稿是否提供实质不同的观看理由。")
    perspectives = report.get("perspectives", {})
    require(all(nonblank(perspectives.get(key)) for key in ("buyer", "conversion", "risk")),
            "缺少买方、转化或平台风险判断。")
    eliminated = report.get("eliminated", {})
    require(set(eliminated) == set(expected) - {winner} and all(map(nonblank, eliminated.values())),
            "需要记录其他每份入围稿未胜出的原因。")
    quote_pool = current["candidates"][winner]
    targets = {q["id"]: tuple(FIELDS[int(n) - 1] for n in re.findall(r"\b(0[1-9]|10)\b", q["fix_target"]))
               for q in job["questions"]}
    targets.update({key: spec[1] for key, spec in MARKETING.items()})
    require(all(targets.values()), "动态题库存在无法对应稿件字段的题目。")
    checks = report.get("checks", [])
    require(isinstance(checks, list) and len(checks) == len(targets)
            and {v.get("id") for v in checks} == set(targets), "动态六题和三项兑现核对必须各有唯一回执。")
    for check in checks:
        field, quote = check.get("field"), check.get("quote")
        require(field in targets[check["id"]] and nonblank(quote) and quote in quote_pool[field],
                f"审稿引文无法在对应字段逐字定位 {check['id']}")
        require(type(check.get("pass")) is bool and nonblank(check.get("reason")),
                "缺少明确的是非与判据。")
        require(check.get("return_to") in {"route", "evidence", "writer", None}
                and (check["pass"] or check.get("return_to") is not None), "失败项必须标明回退环节。")
        if check["pass"] and check["id"] == "DELIVERY":
            claimed = check.get("evidence_ids", [])
            proof = {x["evidence_id"] for x in quote_pool["trace"]["proof"] if x["field"] == "body"}
            require(field == "body" and isinstance(claimed, list) and claimed and set(claimed) <= proof,
                    "正文通过要有正文原句及本候选可追溯证据。")
    return report, targets


def assess(args, job):
    current = round_checked(args, job)
    keys = [k for k, a in current["hard_checks"].items() if a["verdict"] == "PASS"]
    unlocked = {}
    errors = []
    for key, audit in current["hard_checks"].items():
        violations = audit["violations"]
        if not violations:
            continue
        steps = {"evidence" for v in violations if v["layer"] in {"STEP_3_EVIDENCE", "STEP_5_COMPLIANCE"}}
        errors += list(steps)
        unlocked[key] = sorted({field for v in violations for field in diagnostic_fields(v["code"])})
    reviews = []
    if len(keys) >= 2 and not errors:
        require(args.forward and args.reverse, "等待两次独立评审回执。")
        for order, path in (("forward", args.forward), ("reverse", args.reverse)):
            reviews.append(validate_review(load(path), review_packet(job, current, order), current, job))
        first, second = (item[0] for item in reviews)
        require(first["session"] != second["session"] and first["origin"] != second["origin"],
                "正序与反序回执必须来自独立会话。")
        for report, targets in reviews:
            if not report["angles_distinct"]:
                errors.append("writer")
                for key in keys:
                    unlocked[key] = list(FIELDS[2:])
            key = report["winner"]
            for check in (v for v in report["checks"] if not v["pass"]):
                errors.append(check["return_to"])
                related = set(unlocked.get(key, ()))
                for field in set(targets[check["id"]]) | {check["field"]}:
                    related.update(DEPENDENTS.get(field, (field,)))
                unlocked[key] = sorted(related - {"audience", "topic"})
    results = [item[0] for item in reviews]
    if "route" in errors:
        status = "RETURN_TO_ROUTE"
    elif "evidence" in errors:
        status = "NEEDS_EVIDENCE"
    elif not errors and len(results) == 2 and results[0]["winner"] != results[1]["winner"]:
        status = "NEEDS_ARBITRATION"
    elif not errors and len(results) == 2:
        status = "AWAITING_HUMAN_APPROVAL"
    else:
        status = "REVISE" if current["number"] < 2 else "NEEDS_HUMAN"
    record = {"status": status, "job_digest": fingerprint(job), "round_digest": fingerprint(current),
              "unlocked": unlocked, "reviews": results}
    if status == "AWAITING_HUMAN_APPROVAL":
        record["candidate_id"] = results[0]["winner"]
        record["approval_digest"] = fingerprint(record)
    path = args.job / f"assessment-{current['number']}.json"
    if path.exists():
        previous = load(path)
        require(previous == record or previous["status"] == "NEEDS_ARBITRATION",
                "本轮已锁定质检结果。按记录返工，或新建经人工裁决的任务。")
        if previous != record:
            arbitration = load(args.arbitration) if args.arbitration else {}
            require(arbitration.get("previous_digest") == fingerprint(previous)
                    and nonblank(arbitration.get("human")) and nonblank(arbitration.get("reason")),
                    "须记录实际人工裁决及其原回执指纹。")
            write(args.job / f"arbitration-{current['number']}.json",
                  {"previous": previous, "decision": arbitration})
    write(path, record)
    return record


def export(args, job):
    current = round_checked(args, job)
    record = load(args.job / f"assessment-{current['number']}.json")
    require(record["status"] == "AWAITING_HUMAN_APPROVAL"
            and record["round_digest"] == fingerprint(current)
            and record["job_digest"] == fingerprint(job), "当前稿件仍无有效放行结论。")
    require(record["approval_digest"] == fingerprint({k: v for k, v in record.items() if k != "approval_digest"}),
            "审稿结论指纹失效。")
    reviews = record["reviews"]
    require(len(reviews) == 2, "缺少两次独立复核。")
    for report, order in zip(reviews, ("forward", "reverse")):
        validate_review(report, review_packet(job, current, order), current, job)
        require(report["winner"] == record["candidate_id"] and report["angles_distinct"]
                and all(q["pass"] for q in report["checks"]), "本稿尚未达成独立比选和全部质检条件。")
    require(reviews[0]["session"] != reviews[1]["session"] and reviews[0]["origin"] != reviews[1]["origin"],
            "正式稿要求两份分开的评审回执。")
    approval = load(args.approval)
    require(approval.get("approval_digest") == record["approval_digest"]
            and approval.get("candidate_id") == record["candidate_id"]
            and approval.get("mode") == job["mode"], "签核不对应本轮本稿或任务模式。")
    require(approval.get("decision") == "approve" and nonblank(approval.get("human"))
            and nonblank(approval.get("origin")), "等待可追溯的实际人工批准。")
    coverage = approval.get("publication_checks", {})
    required = {"facts", "authorization", "account", "platform_label", "spoken_delivery"}
    require(set(coverage) == required and all(map(nonblank, coverage.values())),
            "终审需逐项说明事实、授权、账号、标识和口播的核对结果。")
    sop = approval.get("sop", {})
    require(set(sop) == {row["id"] for row in job["q1"]}
            and all(v.get("status") in {"pass", "not_applicable"} and nonblank(v.get("reason"))
                    for v in sop.values()), "本平台 Q1 项均需通过或注明不适用依据。")
    extra = approval.get("additional_sop", {})
    full = {v["id"]: v["platform"] for v in load(ROOT / "platform-sop/full-checklist.json")["items"]}
    label = job["q1"][0]["platform"]
    require(isinstance(extra, dict) and all(full.get(k) == label and k not in sop and nonblank(note)
                                           for k, note in extra.items()),
            "新增适用 SOP 核对项必须来自当前平台且记录通过依据。")
    require(args.output.suffix.lower() == ".xlsx", "输出扩展名必须为 .xlsx。")
    from openpyxl import load_workbook

    approved = current["candidates"][record["candidate_id"]]
    route = job["route"]
    verdict = "测试件｜禁止发布" if job["mode"] == "test" else "已独审与人终审"
    row = {**approved, "track": route["track"], "platform": route["platform"], "funnel": route["funnel"],
           "format": route["format"], "verdict": verdict}
    with TemporaryDirectory(dir=args.output.parent) as tmp:
        data = Path(tmp) / "source.json"
        sheet = Path(tmp) / "sheet.xlsx"
        write(data, row)
        subprocess.run([sys.executable, str(ROOT / "skill/scripts/export_xlsx.py"),
                        "--input", str(data), "--output", str(sheet)], check=True, capture_output=True)
        book = load_workbook(sheet, read_only=True)
        try:
            cells = list(book.active.values)
            require(len(cells) == 2 and tuple(cells[1][5:15]) == tuple(row[f] for f in FIELDS)
                    and cells[1][-1] == verdict, "XLSX 回读与签核稿不同。")
        finally:
            book.close()
        sheet.replace(args.output)
    delivery = {"status": "TEST_EXPORTED" if job["mode"] == "test" else "EXPORTED",
                "approval": approval, "assessment": record, "commit": job["commit"],
                "xlsx_sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
                "seven_day_metrics": "waiting_for_publisher"}
    write(args.job / "delivery.json", delivery)
    return {"status": delivery["status"], "xlsx": str(args.output), "sha256": delivery["xlsx_sha256"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("prepare", "draft", "review-requests", "assess", "export"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--job", type=Path, required=True)
        if name == "prepare":
            cmd.add_argument("--task", type=Path, required=True)
            cmd.add_argument("--evidence", type=Path, required=True)
            cmd.add_argument("--task-id", required=True)
            cmd.add_argument("--previous-job", type=Path)
            cmd.add_argument("--mode", choices=("production", "test"), default="production")
        elif name == "draft":
            cmd.add_argument("--candidates", type=Path, required=True)
        elif name == "assess":
            cmd.add_argument("--forward", type=Path)
            cmd.add_argument("--reverse", type=Path)
            cmd.add_argument("--arbitration", type=Path)
        elif name == "export":
            cmd.add_argument("--approval", type=Path, required=True)
            cmd.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.action == "prepare":
            prepare(args)
            return
        with locked(args.job):
            job = load(args.job / "job.json")
            require(job.get("schema") == "smd-job-v1" and job["commit"] == repo_commit(),
                    "当前 GitHub 规则版本与建卡版本不符。")
            for item in job["evidence"]:
                if item.get("local_file"):
                    verify_local_evidence(item, Path(job["evidence_directory"]))
            commands = {"draft": draft, "review-requests": review_requests, "assess": assess, "export": export}
            print(json.dumps(commands[args.action](args, job), ensure_ascii=False, indent=2))
    except Hold as error:
        print(json.dumps({"status": error.status, "detail": str(error)}, ensure_ascii=False))
        sys.exit(2)
    except (OSError, ImportError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "BLOCKED", "detail": str(error)}, ensure_ascii=False))
        sys.exit(2)


if __name__ == "__main__":
    main()
