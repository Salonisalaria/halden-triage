"""C4: one table with both routers: accuracy, macro-F1 and misroutes per 1,000 complaints.
Both routers are scored on the SAME eval-40; the classical router is also shown on its 4,000-row held-out split.
Writes results/comparison.md (pasted into the memo's Results section). No LLM calls.
"""
import json
import pandas as pd
import config
from common import RESULTS, save_json

cls = json.load(open(RESULTS / "classical_runs.json"))
win = cls["winner_by_heldout_macro_f1"]
rows = [
    {"router": f"Classical TF-IDF + LR ({win})", "eval set": "held-out split (4,000)", **cls[win]["heldout"]},
    {"router": f"Classical TF-IDF + LR ({win})", "eval set": "eval-40", **cls[win]["eval40"]},
]
llm_path = RESULTS / f"c3_llm_scores_v1_{config.ROUTER_PROVIDER}.json"
if llm_path.exists():
    llm = json.load(open(llm_path))
    rows.append({"router": f"LLM ({config.ROUTER_MODEL}, prompt v1)", "eval set": "eval-40",
                 "accuracy": llm["accuracy"], "macro_f1": llm["macro_f1"],
                 "misroutes_per_1000": llm["misroutes_per_1000"]})
v2_path = RESULTS / f"c3_llm_scores_v2_{config.ROUTER_PROVIDER}.json"
if v2_path.exists():
    v2 = json.load(open(v2_path))
    rows.append({"router": f"LLM ({config.ROUTER_MODEL}, prompt v2)", "eval set": "eval-40",
                 "accuracy": v2["accuracy"], "macro_f1": v2["macro_f1"], "misroutes_per_1000": v2["misroutes_per_1000"]})
rows.append({"router": "Always 'Credit reporting'", "eval set": "eval-40 (5 per desk)",
             "accuracy": 0.125, "macro_f1": round(0.125 * 2 / 1.125 / 8, 4), "misroutes_per_1000": 875.0})

tab = pd.DataFrame(rows)
md = tab.to_markdown(index=False)
(RESULTS / "comparison.md").write_text(md + "\n")
save_json(rows, "comparison.json")
print(md)
if not llm_path.exists():
    print("\n(LLM row missing: run c3_llm_router.py first.)")
