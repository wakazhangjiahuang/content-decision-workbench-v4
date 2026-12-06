#!/usr/bin/env python3
"""V4.2 Step 5: Deterministic 0-AI Hard Gate Scanner (Rubric-Gate style)."""
import argparse, json, os, pathlib, re, sys

def get_kb_root():
    env = os.environ.get("KB_ROOT")
    return pathlib.Path(env).resolve() if env else pathlib.Path(__file__).resolve().parents[2]

def load_rules(root=None):
    r = root or get_kb_root()
    return json.loads((r / "kernel/judges/hard_gate_rules.json").read_text(encoding="utf-8"))

def title_pairs(title):
    characters = [char for char in title.lower() if char.isalnum()]
    return {a + b for a, b in zip(characters, characters[1:])} or set(characters)

def marked_line(text, name):
    match = re.search(r"^\s*\[" + name + r"\][ \t]*(.+)$", text, flags=re.IGNORECASE | re.MULTILINE)
    return match[1].strip() if match else ""

def evaluate_text(text, fmt="F2", evidence="L3", cover_main="", cover_sub="", rules=None, hook="", calling="", body=""):
    rules = rules or load_rules()
    violations = []

    # 1. [NEED: marker check
    scanned = "\n".join((text, cover_main, cover_sub, hook, calling))
    if re.search(rules["need_pattern"], scanned, re.IGNORECASE):
        violations.append({"code": "UNFILLED_NEED_MARKER", "layer": "STEP_3_EVIDENCE", "detail": "含未补齐的 [NEED:] 占位符，严禁放行。"})

    # 2. Banned AI tells
    for w in rules["banned_ai_tells"]:
        if w in scanned:
            violations.append({"code": "BANNED_AI_TELL", "layer": "STEP_4_WRITER", "detail": f"命中说教/AI味禁用词：{w}"})

    # 3. Direct off-platform contact redline
    for w in rules["banned_direct_contact"]:
        if w in scanned:
            violations.append({"code": "OFF_PLATFORM_CONTACT", "layer": "STEP_5_COMPLIANCE", "detail": f"命中站外硬导流红线词：{w}"})

    # 4. Calling homework anti-pattern
    for pat in rules["calling_homework_patterns"]:
        if re.search(pat, calling or marked_line(text, "calling") or text):
            violations.append({"code": "CALLING_HOMEWORK_TRAP", "layer": "STEP_4_WRITER", "detail": f"Calling 命中给观众布置繁琐作业模式：{pat}"})

    # 5. Cover main length
    cover_length = sum(rules["latin_letter_weight"] if re.fullmatch(r"[A-Za-z]", char) else 1
                       for char in cover_main if not char.isspace())
    if cover_length > rules["max_cover_main_chars"]:
        violations.append({"code": "COVER_MAIN_TOO_LONG", "layer": "STEP_4_WRITER", "detail": f"主标题视觉字数超长（{cover_length:g} > {rules['max_cover_main_chars']}）"})

    # Compare normalized adjacent character pairs against the shorter title.
    main_pairs, sub_pairs = title_pairs(cover_main), title_pairs(cover_sub)
    denominator = min(len(main_pairs), len(sub_pairs))
    limit = rules.get("max_subtitle_overlap_ratio", 1)
    if denominator and len(main_pairs & sub_pairs) / denominator > limit:
        violations.append({"code": "SUBTITLE_OVERLAP", "layer": "STEP_4_WRITER", "detail": f"主副标题相邻字对重合率超过 {limit:.0%}"})

    opening = hook.strip() or marked_line(text, "hook")
    main_content = body.strip() or marked_line(text, "judgment") or (text if hook.strip() else "")
    clean = lambda value: value.strip().rstrip("。！？.!?；;")
    if clean(opening) and (clean(opening) == clean(main_content)
                           or clean(opening) in [clean(line) for line in re.split(r"[。！？；\n]+", main_content)]):
        violations.append({"code": "HOOK_DUPLICATED_IN_BODY", "layer": "STEP_4_WRITER", "detail": "正文逐字重复了 0–3 秒开场。"})

    # 6. F5 short-form length check
    if fmt == "F5" and len(text.strip()) > rules["max_f5_total_chars"]:
        violations.append({"code": "F5_TOO_LONG", "layer": "STEP_4_WRITER", "detail": f"F5 情绪氛围短稿超长（{len(text.strip())} > {rules['max_f5_total_chars']}字）"})

    # 7. Evidence level overclaim
    for bad_claim in rules.get("evidence_overclaim_rules", {}).get(evidence, []):
        if bad_claim in scanned:
            violations.append({"code": "EVIDENCE_OVERCLAIM", "layer": "STEP_3_EVIDENCE", "detail": f"证据等级 {evidence} 禁止越级主张：{bad_claim}"})

    return {
        "verdict": "PASS" if not violations else "BLOCK",
        "violation_count": len(violations),
        "violations": violations
    }

def main():
    ap = argparse.ArgumentParser(description="V4.2 Zero-AI Hard Gate")
    ap.add_argument("--input", required=True, help="Path to text or JSON script")
    ap.add_argument("--format", dest="fmt")
    ap.add_argument("--evidence")
    ap.add_argument("--receipt", action="store_true", help="Return a structured draft and its audit for the workbench")
    args = ap.parse_args()

    raw = pathlib.Path(args.input).read_text(encoding="utf-8")
    obj = {"text": raw}
    if args.input.endswith(".json"):
        obj = json.loads(raw)
        if not isinstance(obj, dict):
            ap.error("Expected one draft JSON object")

    structured = "\n".join(obj[k] for k in ("bridge_3_8", "body", "comment") if isinstance(obj.get(k), str))
    draft = {
        **obj,
        "text": obj.get("text", structured),
        "cover_main": obj.get("cover_main", ""), "cover_sub": obj.get("cover_sub", ""),
        "format": args.fmt or obj.get("format", "F2"),
        "evidence": args.evidence or obj.get("evidence", "L3"),
    }
    for key in ("text", "cover_main", "cover_sub", "format", "evidence", "hook_0_3", "calling", "body"):
        if not isinstance(draft.get(key, ""), str):
            ap.error(f"{key} must be a string")
    if not draft["text"].strip() or draft["format"] not in {"F1", "F2", "F3", "F4", "F5"} or draft["evidence"] not in {"L1", "L2", "L3", "L4", "L5"}:
        ap.error("Expected nonempty draft text and valid format and evidence labels")
    res = evaluate_text(draft["text"], fmt=draft["format"], evidence=draft["evidence"],
                        cover_main=draft["cover_main"], cover_sub=draft["cover_sub"],
                        hook=draft.get("hook_0_3", ""), calling=draft.get("calling", ""), body=draft.get("body", ""))
    result = {"schema": "content-decision-audit-v1", "draft": draft, "audit": res} if args.receipt else res
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if res["verdict"] == "PASS" else 1)

if __name__ == "__main__":
    main()
