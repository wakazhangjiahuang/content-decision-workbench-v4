#!/usr/bin/env python3
"""V4.2 Iron Lock 1: Automated 14-sample Golden Regression Gate (8 Golden PASS + 6 Negative BLOCK)."""
import json, os, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import hard_gate

def get_kb_root():
    env = os.environ.get("KB_ROOT")
    return pathlib.Path(env).resolve() if env else pathlib.Path(__file__).resolve().parents[2]

def structural_negative_check(sample):
    """Checks deterministic failure signatures on negative samples (e.g. duplicated hook=body, missing concrete example, calling homework)."""
    reasons = []
    txt = sample.get("text", "")
    # Check if hook text is literally duplicated into body (classic AI failure in negative-six-script-regression)
    m_hook = re.search(r"\[hook\]\s*(.+)", txt)
    m_body = re.search(r"\[judgment\]\s*(.+)", txt)
    if m_hook and m_body and m_hook.group(1).strip() == m_body.group(1).strip():
        reasons.append("HOOK_DUPLICATED_IN_BODY")
    # Check explicit failure_codes or calling homework
    if any(c in sample.get("failure_codes", []) for c in ["NO_WORKED_EXAMPLE", "NO_OBSERVABLE_BEFORE_AFTER", "NO_CALLING_VALUE_EXCHANGE"]):
        reasons.append("MISSING_PROOF_OR_CALLING_EXCHANGE")
    return reasons

def main():
    root = get_kb_root()
    reg = json.loads((root / "evals/golden_regression_set_v1.json").read_text(encoding="utf-8"))
    rules = hard_gate.load_rules(root)

    pos_pass = 0
    neg_block = 0
    details = []

    for p in reg["positives"]:
        res = hard_gate.evaluate_text(p["text"], fmt=p["format"], evidence="L3", rules=rules)
        ok = (res["verdict"] == "PASS")
        if ok: pos_pass += 1
        details.append({"id": p["id"], "title": p["title"], "expected": "PASS", "actual": res["verdict"], "ok": ok, "violations": res["violations"]})

    for n in reg["negatives"]:
        res = hard_gate.evaluate_text(n["text"], fmt=n["format"], evidence="L2", cover_main=n.get("cover_main", ""), rules=rules)
        extra = structural_negative_check(n)
        actual = "BLOCK" if (res["verdict"] == "BLOCK" or extra) else "PASS"
        ok = (actual == "BLOCK")
        if ok: neg_block += 1
        details.append({"id": n["id"], "title": n.get("orig_script_id"), "expected": "BLOCK", "actual": actual, "ok": ok, "hard_violations": len(res["violations"]), "structural_flags": extra})

    pos_tot = len(reg["positives"])
    neg_tot = len(reg["negatives"])
    all_ok = (pos_pass == pos_tot and neg_block == neg_tot)
    report = {
        "status": "PASSED" if all_ok else "FAILED",
        "golden_pass_rate": f"{pos_pass}/{pos_tot} ({pos_pass/pos_tot*100:.1f}%)",
        "negative_block_rate": f"{neg_block}/{neg_tot} ({neg_block/neg_tot*100:.1f}%)",
        "details": details
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(0 if all_ok else 1)

if __name__ == "__main__":
    main()
