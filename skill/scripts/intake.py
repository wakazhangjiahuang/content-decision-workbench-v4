#!/usr/bin/env python3
"""V4.2 Step 1-2: Validate 3D variables, run 6 conflict rules, assemble 6 Jev questions & top-2 edit pairs."""
import argparse, json, os, pathlib, sys

def get_kb_root():
    env = os.environ.get("KB_ROOT")
    if env:
        return pathlib.Path(env).resolve()
    return pathlib.Path(__file__).resolve().parents[2]

def load_json(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))

def load_jsonl(p):
    rows = []
    if pathlib.Path(p).exists():
        for line in pathlib.Path(p).read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    return rows

def check_conflicts(rules, platform, funnel, fmt, evidence):
    blocks, warns = [], []
    for r in rules:
        w = r["when"]
        match = True
        if "platform" in w and w["platform"] != platform: match = False
        if "funnel" in w and w["funnel"] != funnel: match = False
        if "format" in w and w["format"] != fmt: match = False
        if "evidence_level_in" in w and evidence not in w["evidence_level_in"]: match = False
        if match:
            entry = {"id": r["id"], "level": r["level"], "message": r["message"]}
            (blocks if r["level"] == "BLOCK" else warns).append(entry)
    return blocks, warns

def retrieve_top_diffs(pairs, track, platform, funnel, fmt, k=2):
    scored = []
    for p in pairs:
        s = (3 if p.get("track") == track else 0) + (2 if p.get("format") == fmt else 0) + (1 if p.get("platform") == platform else 0) + (1 if p.get("funnel") == funnel else 0)
        scored.append((s, p))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [x[1] for x in scored[:k]]

def main():
    ap = argparse.ArgumentParser(description="V4.2 Intake & 3D Router")
    ap.add_argument("--track", required=True)
    ap.add_argument("--platform", required=True, choices=["P-XHS", "P-DY", "P-WX"])
    ap.add_argument("--funnel", required=True, choices=["G-L1", "G-L2", "G-L3", "G-L4"])
    ap.add_argument("--format", required=True, dest="fmt", choices=["F1", "F2", "F3", "F4", "F5"])
    ap.add_argument("--evidence", default="L3", choices=["L1", "L2", "L3", "L4", "L5"])
    ap.add_argument("--fact", default="", help="Fact text or path to fact file")
    args = ap.parse_args()

    root = get_kb_root()
    blocks_12 = load_json(root / "kernel/blocks/12_blocks.json")
    jev_24 = load_json(root / "kernel/judges/24_jev_questions.json")["questions"]
    conflicts = load_json(root / "kernel/judges/conflict_rules.json")["rules"]
    pairs = load_jsonl(root / "corpus/edit_pairs.jsonl")
    m_menu = load_json(root / "kernel/blocks/marketing_formulas_menu.json")

    blk, wrn = check_conflicts(conflicts, args.platform, args.funnel, args.fmt, args.evidence)
    if blk:
        print(json.dumps({"status": "BLOCKED_BY_CONFLICT", "blocks": blk, "warnings": wrn}, ensure_ascii=False, indent=2))
        sys.exit(1)

    p_obj = next(x for x in blocks_12["platforms"] if x["id"] == args.platform)
    g_obj = next(x for x in blocks_12["funnels"] if x["id"] == args.funnel)
    f_obj = next(x for x in blocks_12["formats"] if x["id"] == args.fmt)

    q_ids = p_obj["q_ids"] + g_obj["q_ids"] + f_obj["q_ids"]
    dynamic_6q = [{"id": qid, **jev_24[qid]} for qid in q_ids]
    top_diffs = retrieve_top_diffs(pairs, args.track, args.platform, args.funnel, args.fmt, k=2)

    fact_text = args.fact
    if fact_text and os.path.isfile(fact_text):
        fact_text = pathlib.Path(fact_text).read_text(encoding="utf-8")

    out = {
        "status": "READY",
        "triple": {"track": args.track, "platform": args.platform, "funnel": args.funnel, "format": args.fmt, "evidence": args.evidence},
        "warnings": wrn,
        "template_guide": {
            "platform_guide": p_obj["opening_guide"],
            "funnel_calling_slot": g_obj["calling_slot"],
            "format_skeleton": f_obj["skeleton"]
        },
        "matched_marketing_candidates": {
            "hooks_3": [h for h in m_menu["spoken_hooks"] if args.fmt in h.get("formats", [])][:3],
            "body_formulas_2": [b for b in m_menu["body_formulas"] if args.fmt in b.get("formats", [])][:2],
            "cta_seeds_2": [c for c in m_menu["cta_comment_seeds"] if args.funnel in c.get("funnels", [])][:2],
            "cover_v4_principles": m_menu["cover_title_v4_principles"][:3]
        },
        "dynamic_6_questions": dynamic_6q,
        "retrieved_edit_pairs": top_diffs,
        "fact_card_preview": fact_text[:300]
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
