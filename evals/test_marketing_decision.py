"""Exercise the public CLI with a demonstrably test-only approval."""
import hashlib
import json
import re
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skill/scripts/marketing_decision.py"
FIELDS = ("audience", "topic", "angle", "cover_main", "cover_sub", "hook_0_3",
          "bridge_3_8", "body", "calling", "comment")


def save(folder, name, value):
    path = folder / name
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    return path


def fixtures(folder):
    packet = json.loads((ROOT / "evals/acceptance/GOLD-05/intake-v42.json").read_text())
    route = packet["input"]
    route["source"] = "公开样稿 original.md"
    raw = folder / "original.md"
    raw.write_bytes((ROOT / "evals/acceptance/GOLD-05/original.md").read_bytes())
    excerpt = next(line for line in raw.read_text().splitlines() if line.strip())
    facts = {
        "items": [{"id": "E01", "kind": "text", "reference": route["source"], "locator": "首个标题",
                   "excerpt": excerpt, "supports": "验证来源定位，不主张成交或耗时效果。",
                   "authorization": "public", "verified_by": "回归测试", "local_file": raw.name,
                   "file_sha256": hashlib.sha256(raw.read_bytes()).hexdigest()}]
    }
    drafts = []
    for key, angle, benefit in [
        ("A", "从买家原问找第一段", "观众能找出有真实问答的片段"),
        ("B", "看屏幕是否直接举证", "观众能筛出可展示证据的片段"),
        ("C", "先排除缺上下文片段", "观众能避免造成误读的截取"),
    ]:
        body = "先把观众问句和对应画面配成一组。只有一句总结、缺少配套画面时，暂缓剪出。"
        drafts.append({
            "id": key, "audience": route["audience"], "topic": route["topic"], "angle": angle,
            "cover_main": "直播回放先剪哪段", "cover_sub": "展示选段依据",
            "hook_0_3": "先暂停，屏幕上的这一小段才是关键。",
            "bridge_3_8": "把问题和画面摆在一起，马上就能核对它们是否对应。",
            "body": body, "calling": "有分歧的片段可以留到下一轮对比。", "comment": "先对齐原问和取证画面。",
            "trace": {"benefit": benefit, "boundary": "限定为回放选段示例", "proof": [
                {"evidence_id": "E01", "field": "body", "script_quote": body.split("。")[0]}]},
        })
    return packet, facts, drafts


def reviewer(packet, worker, winner="A"):
    draft = next(row for row in packet["candidates"] if row["id"] == winner)
    checks = []
    for q in packet["questions"]:
        field = FIELDS[int(re.search(r"[0-9]{2}", q["fix_target"])[0]) - 1]
        checks.append({"id": q["id"], "pass": True, "field": field, "quote": draft[field],
                       "reason": "机器测试占位。"})
    checks += [
        {"id": "CLICK", "pass": True, "field": "hook_0_3", "quote": draft["hook_0_3"], "reason": "测试占位。"},
        {"id": "DELIVERY", "pass": True, "field": "body", "quote": draft["body"], "reason": "测试占位。",
         "evidence_ids": ["E01"]},
        {"id": "ACTION", "pass": True, "field": "calling", "quote": draft["calling"], "reason": "测试占位。"},
    ]
    return {
        "mode": packet["mode"], "request_digest": packet["digest"], "order": packet["order"],
        "session": worker, "origin": f"测试回执 {worker}", "winner": winner, "angles_distinct": True,
        "angle_reason": "测试占位。", "perspectives": dict.fromkeys(("buyer", "conversion", "risk"), "测试占位。"),
        "eliminated": {row["id"]: "测试占位。" for row in packet["candidates"] if row["id"] != winner},
        "checks": checks,
    }


def run(folder):
    job = folder / "job"
    packet, facts, drafts = fixtures(folder)

    def cmd(action, *args, status, job_path=job):
        result = subprocess.run([sys.executable, "-B", str(CLI), action, "--job", str(job_path),
                                 *map(str, args)], cwd=ROOT, capture_output=True, text=True, encoding="utf8")
        assert result.stdout.strip(), result.stderr
        out = json.loads(result.stdout)
        assert out["status"] == status, (action, status, out)
        return out

    task_file = save(folder, "task.json", packet)
    facts_file = save(folder, "facts.json", facts)
    draft_file = save(folder, "drafts.json", drafts)

    def prepare(target, status, task=task_file, evidence=facts_file):
        return cmd("prepare", "--task", task, "--evidence", evidence,
                   "--task-id", "TEST-V42", "--mode", "test", job_path=target, status=status)

    prepare(folder / "no-proof", "NEEDS_EVIDENCE", evidence=save(folder, "missing.json", {"items": []}))
    broken = json.loads(task_file.read_text())
    broken["input"]["authorization"] = "unknown"
    prepare(folder / "no-auth", "NEEDS_INPUT", task=save(folder, "no-auth.json", broken))
    broken["input"].update({"authorization": "public", "funnel": "G-L4", "format": "F5"})
    prepare(folder / "conflict", "BLOCKED_BY_CONFLICT", task=save(folder, "conflict.json", broken))
    prepare(job, "EVIDENCE_RECORDED")
    cmd("assess", status="BLOCKED")
    cmd("draft", "--candidates", draft_file, status="HARD_CHECKED")
    cmd("review-requests", status="REVIEW_REQUESTED")
    forward = json.loads((job / "review-forward.json").read_text())
    reverse = json.loads((job / "review-reverse.json").read_text())
    assert [v["id"] for v in forward["candidates"]] == ["A", "B", "C"]
    assert [v["id"] for v in reverse["candidates"]] == ["C", "B", "A"]
    assert forward["candidates"][0]["proof"][0]["evidence_id"] == "E01"
    f = reviewer(forward, "test-forward")
    r = reviewer(reverse, "test-reverse")
    fw = save(folder, "f.json", f)
    rv = save(folder, "r.json", r)

    def assess(a=fw, b=rv, *, status, job_path=job):
        return cmd("assess", "--forward", a, "--reverse", b, status=status, job_path=job_path)

    assess(fw, fw, status="BLOCKED")
    assess(fw, save(folder, "same-session.json", {**r, "session": f["session"]}), status="BLOCKED")
    with_wrong = {**r, "checks": [{**r["checks"][0], "quote": "稿件里从没出现过的句子"}, *r["checks"][1:]]}
    assess(fw, save(folder, "false-quote.json", with_wrong), status="BLOCKED")
    off_field = dict(r["checks"][0], field="comment", quote=drafts[0]["comment"])
    assess(fw, save(folder, "off-field.json", dict(r, checks=[off_field, *r["checks"][1:]])),
           status="BLOCKED")
    assess(fw, save(folder, "missing-six.json", {**r, "checks": r["checks"][:-1]}), status="BLOCKED")
    abstention_job = folder / "held"
    prepare(abstention_job, "EVIDENCE_RECORDED")
    cmd("draft", "--candidates", draft_file, status="HARD_CHECKED", job_path=abstention_job)
    cmd("review-requests", status="REVIEW_REQUESTED", job_path=abstention_job)
    clash_f = json.loads((abstention_job / "review-forward.json").read_text())
    clash_r = json.loads((abstention_job / "review-reverse.json").read_text())
    assess(save(folder, "clash-f.json", reviewer(clash_f, "c1")),
           save(folder, "clash-r.json", reviewer(clash_r, "c2", "B")),
           status="NEEDS_ARBITRATION", job_path=abstention_job)

    revised = folder / "revised"
    prepare(revised, "EVIDENCE_RECORDED")
    generic = drafts[0].copy()
    generic["body"] = "要结合自身实际情况，把下一步做好。"
    generic["trace"] = {**generic["trace"], "proof": [
        {"evidence_id": "E01", "field": "body", "script_quote": generic["body"]}]}
    generic_inputs = save(folder, "generic.json", [generic, *drafts[1:]])
    cmd("draft", "--candidates", generic_inputs, status="HARD_CHECKED", job_path=revised)
    cmd("review-requests", status="REVIEW_REQUESTED", job_path=revised)
    open_f = reviewer(json.loads((revised / "review-forward.json").read_text()), "g1")
    open_r = reviewer(json.loads((revised / "review-reverse.json").read_text()), "g2")
    for report in (open_f, open_r):
        row = next(x for x in report["checks"] if x["id"] == "DELIVERY")
        row.update({"pass": False, "reason": "未给选段方法", "return_to": "writer"})
    self_f = save(folder, "generic-f.json", open_f)
    self_r = save(folder, "generic-r.json", open_r)
    assess(self_f, self_r, status="REVISE", job_path=revised)
    wrong = {**drafts[1], "comment": "夹带未获准重写的字段"}
    cmd("draft", "--candidates", save(folder, "wrong-edits.json", [drafts[0], wrong, drafts[2]]),
        job_path=revised, status="BLOCKED")
    cmd("draft", "--candidates", draft_file, job_path=revised, status="HARD_CHECKED")
    assess(self_f, self_r, status="BLOCKED", job_path=revised)

    verdict = assess(status="AWAITING_HUMAN_APPROVAL")
    job_data = json.loads((job / "job.json").read_text())
    approval = {
        "mode": "test", "decision": "approve", "human": "测试操作者占位",
        "origin": "测试夹具，不具备实际发布授权", "candidate_id": verdict["candidate_id"],
        "approval_digest": verdict["approval_digest"],
        "publication_checks": dict.fromkeys(("facts", "authorization", "account", "platform_label", "spoken_delivery"),
                                            "测试占位"),
        "sop": {row["id"]: {"status": "not_applicable", "reason": "测试任务没有实际账号"}
                for row in job_data["q1"]},
    }

    def export(record, status):
        return cmd("export", "--approval", save(folder, "approval.json", record),
                   "--output", folder / "result.xlsx", status=status)

    export({**approval, "mode": "production"}, "BLOCKED")
    export({**approval, "sop": {}}, "BLOCKED")
    export({**approval, "approval_digest": "stale"}, "BLOCKED")
    export({**approval, "human": ""}, "BLOCKED")
    export(approval, "TEST_EXPORTED")
    assert (job / "delivery.json").is_file()
    original = folder / "original.md"
    source = original.read_bytes()
    original.write_bytes(source + b"changed")
    export(approval, "BLOCKED")
    original.write_bytes(source)
    altered = json.loads((job / "round-0.json").read_text())
    altered["candidates"]["A"]["body"] += "增加未经审查的主张。"
    save(job, "round-0.json", altered)
    export(approval, "BLOCKED")


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        run(Path(temp))
    print("PASS: evidence, routing, hard gate, independent reviews, local rewrite, approval and XLSX read-back")
