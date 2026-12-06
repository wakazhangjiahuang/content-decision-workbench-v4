#!/usr/bin/env python3
"""V4.2 Step 1-2: Validate 3D variables, run 6 conflict rules, assemble 6 Jev questions & top-2 edit pairs."""
import argparse, json, os, pathlib, subprocess, sys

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
        if s:
            scored.append((s, p))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [x[1] for x in scored[:k]]

def prepare_packet(root, filename):
    data = load_json(filename)
    contract = load_json(root / "kernel/intake-contract.json")
    if data.get("schema") != contract["schema"] or not isinstance(data.get("input"), dict):
        raise ValueError("Expected a cdw-task-v1 JSON exported by the workbench")
    track = data["input"].get("track")
    tracks = {}
    if track in contract["track_labels"]:
        directory = root / "tracks" / track
        tracks[track] = {
            "accounts": load_json(directory / "02_accounts.json"),
            "external_data": load_json(directory / "03_external_data.json"),
        }
    kb = {
        "intakeContract": contract, "blocks": load_json(root / "kernel/blocks/12_blocks.json"),
        "marketingMenu": load_json(root / "kernel/blocks/marketing_formulas_menu.json"),
        "conflicts": load_json(root / "kernel/judges/conflict_rules.json"),
        "hardGate": load_json(root / "kernel/judges/hard_gate_rules.json"),
        "jev24": load_json(root / "kernel/judges/24_jev_questions.json"),
        "tracks": tracks, "corpus": {"editPairs": load_jsonl(root / "corpus/edit_pairs.jsonl")},
        "prompts": {"writer": (root / "kernel/prompts/01_offensive_writer_prompt.md").read_text(encoding="utf-8")},
    }
    runner = """const {prepareIntake} = require(process.argv[1]);
const {kb, input} = JSON.parse(require('fs').readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(prepareIntake(kb, input)));"""
    try:
        result = subprocess.run(["node", "-e", runner, str(root / "workbench/intake.js")],
                                input=json.dumps({"kb": kb, "input": data["input"]}),
                                capture_output=True, text=True, encoding="utf-8", check=True)
    except FileNotFoundError as error:
        raise ValueError("Node.js is required to execute the shared intake validator with --packet") from error
    except subprocess.CalledProcessError as error:
        raise ValueError("Task JSON could not be validated by the shared intake validator") from error
    return json.loads(result.stdout)


def main():
    ap = argparse.ArgumentParser(description="V4.2 Intake & 3D Router")
    ap.add_argument("--packet", help="Revalidate and regenerate a workbench task JSON")
    ap.add_argument("--track")
    ap.add_argument("--platform", choices=["P-XHS", "P-DY", "P-WX"])
    ap.add_argument("--funnel", choices=["G-L1", "G-L2", "G-L3", "G-L4"])
    ap.add_argument("--format", dest="fmt", choices=["F1", "F2", "F3", "F4", "F5"])
    ap.add_argument("--evidence", default="L3", choices=["L1", "L2", "L3", "L4", "L5"])
    ap.add_argument("--fact", default="", help="Fact text or path to fact file")
    args = ap.parse_args()

    root = get_kb_root()
    if args.packet:
        try:
            out = prepare_packet(root, args.packet)
        except (ValueError, OSError) as error:
            ap.error(str(error))
        print(json.dumps(out, ensure_ascii=False, indent=2))
        sys.exit(0 if out["status"] == "READY" else 1)

    contract = load_json(root / "kernel/intake-contract.json")
    if args.track not in contract["track_labels"] or args.track.startswith("_") or not all([args.platform,args.funnel,args.fmt]):
        ap.error("Provide --packet or select a valid track, platform, funnel, and format for routing preview")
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
        "status": "ROUTE_PREVIEW",
        "note": "路由预览。要核对证据和账号入口并生成完整启动 Prompt，请使用 --packet。",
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
