#!/usr/bin/env python3
"""V4.2 Iron Lock 1: Automated 14-sample Golden Regression Gate (8 Golden PASS + 6 Negative BLOCK)."""
import json, os, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import hard_gate

def get_kb_root():
    env = os.environ.get("KB_ROOT")
    return pathlib.Path(env).resolve() if env else pathlib.Path(__file__).resolve().parents[2]

def main():
    root = get_kb_root()
    reg = json.loads((root / "evals/golden_regression_set_v1.json").read_text(encoding="utf-8"))
    rules = hard_gate.load_rules(root)

    pos_pass = 0
    neg_block = 0
    details = []

    results = {"positives": 0, "negatives": 0}
    for group, expected in (("positives", "PASS"), ("negatives", "BLOCK")):
        for sample in reg[group]:
            # Class labels, human scores, reasons, and title metadata are omitted from scanner input.
            res = hard_gate.evaluate_text(sample["text"], fmt=sample["format"], evidence="L3", rules=rules)
            ok = res["verdict"] == expected
            results[group] += int(ok)
            details.append({"id": sample["id"], "expected": expected, "actual": res["verdict"],
                            "ok": ok, "violations": res["violations"]})
    pos_pass, neg_block = results["positives"], results["negatives"]

    pos_tot = len(reg["positives"])
    neg_tot = len(reg["negatives"])
    all_ok = (pos_pass == pos_tot and neg_block == neg_tot)
    report = {
        "status": "PASSED" if all_ok else "FAILED",
        "inputs": ["text","format", "fixed L3 for both classes"],
        "golden_pass_rate": f"{pos_pass}/{pos_tot} ({pos_pass/pos_tot*100:.1f}%)",
        "negative_block_rate": f"{neg_block}/{neg_tot} ({neg_block/neg_tot*100:.1f}%)",
        "details": details
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(0 if all_ok else 1)

if __name__ == "__main__":
    main()
