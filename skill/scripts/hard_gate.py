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

def evaluate_text(text, fmt="F2", evidence="L3", cover_main="", cover_sub="", rules=None):
    rules = rules or load_rules()
    violations = []

    # 1. [NEED: marker check
    if rules["need_marker"] in text:
        violations.append({"code": "UNFILLED_NEED_MARKER", "layer": "STEP_3_EVIDENCE", "detail": "含未补齐的 [NEED:] 占位符，严禁放行。"})

    # 2. Banned AI tells
    for w in rules["banned_ai_tells"]:
        if w in text:
            violations.append({"code": "BANNED_AI_TELL", "layer": "STEP_4_WRITER", "detail": f"命中说教/AI味禁用词：{w}"})

    # 3. Direct off-platform contact redline
    for w in rules["banned_direct_contact"]:
        if w in text:
            violations.append({"code": "OFF_PLATFORM_CONTACT", "layer": "STEP_5_COMPLIANCE", "detail": f"命中站外硬导流红线词：{w}"})

    # 4. Calling homework anti-pattern
    for pat in rules["calling_homework_patterns"]:
        if re.search(pat, text):
            violations.append({"code": "CALLING_HOMEWORK_TRAP", "layer": "STEP_4_WRITER", "detail": f"Calling 命中给观众布置繁琐作业模式：{pat}"})

    # 5. Cover main length
    if cover_main and len(cover_main.strip()) > rules["max_cover_main_chars"]:
        violations.append({"code": "COVER_MAIN_TOO_LONG", "layer": "STEP_4_WRITER", "detail": f"主标题超长（{len(cover_main.strip())} > {rules['max_cover_main_chars']}字）"})

    # Compare normalized adjacent character pairs against the shorter title.
    main_pairs, sub_pairs = title_pairs(cover_main), title_pairs(cover_sub)
    denominator = min(len(main_pairs), len(sub_pairs))
    limit = rules.get("max_subtitle_overlap_ratio", 1)
    if denominator and len(main_pairs & sub_pairs) / denominator > limit:
        violations.append({"code": "SUBTITLE_OVERLAP", "layer": "STEP_4_WRITER", "detail": f"主副标题相邻字对重合率超过 {limit:.0%}"})

    # 6. F5 short-form length check
    if fmt == "F5" and len(text.strip()) > rules["max_f5_total_chars"]:
        violations.append({"code": "F5_TOO_LONG", "layer": "STEP_4_WRITER", "detail": f"F5 情绪氛围短稿超长（{len(text.strip())} > {rules['max_f5_total_chars']}字）"})

    # 7. Evidence level overclaim
    for bad_claim in rules.get("evidence_overclaim_rules", {}).get(evidence, []):
        if bad_claim in text:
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

    draft = {
        **obj,
        "text": obj.get("text", json.dumps(obj, ensure_ascii=False)),
        "cover_main": obj.get("cover_main", ""), "cover_sub": obj.get("cover_sub", ""),
        "format": args.fmt or obj.get("format", "F2"),
        "evidence": args.evidence or obj.get("evidence", "L3"),
    }
    for key in ("text", "cover_main", "cover_sub", "format", "evidence"):
        if not isinstance(draft[key], str):
            ap.error(f"{key} must be a string")
    res = evaluate_text(draft["text"], fmt=draft["format"], evidence=draft["evidence"],
                        cover_main=draft["cover_main"], cover_sub=draft["cover_sub"])
    result = {"schema": "content-decision-audit-v1", "draft": draft, "audit": res} if args.receipt else res
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if res["verdict"] == "PASS" else 1)

if __name__ == "__main__":
    main()
