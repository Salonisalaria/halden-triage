"""Bonus: hybrid router. The classical router answers when its top probability >= threshold;
otherwise the complaint goes to the LLM.

Part 1 (no LLM calls): on the 4,000 held-out complaints, how accurate is the classical router on the
complaints it is confident about, and what share would go to the LLM at each threshold?
Part 2 (no NEW LLM calls): on the eval-40, combine the classical answers with the v1 LLM answers
already logged in C3, and score the hybrid at each threshold.
"""
import json
import joblib
import numpy as np
import pandas as pd
import config
from common import load_sample, load_eval40, stratified_split, scores, save_json, RESULTS

best = joblib.load(RESULTS / "best_classical.joblib")
model = best["model"]
_, test = stratified_split(load_sample())
ev = load_eval40()

THRESHOLDS = [0.5, 0.6, 0.7, 0.8, 0.9]


def conf_pred(texts):
    p = model.predict_proba(texts)
    return model.classes_[p.argmax(1)], p.max(1)


hp, hc = conf_pred(test["narrative"])
held_rows = []
for t in THRESHOLDS:
    sure = hc >= t
    held_rows.append({
        "threshold": t,
        "share_sent_to_llm": round(float((~sure).mean()), 3),
        "llm_calls_per_1000": int(round((~sure).mean() * 1000)),
        "classical_acc_on_confident": round(float((hp[sure] == test["desk"].values[sure]).mean()), 3),
        "classical_acc_on_unsure": round(float((hp[~sure] == test["desk"].values[~sure]).mean()), 3),
        "share_of_all_classical_errors_in_unsure": round(float(((hp != test["desk"].values) & ~sure).sum()
                                                               / max(1, (hp != test["desk"].values).sum())), 3),
    })
held_tab = pd.DataFrame(held_rows)
held_tab.to_csv(RESULTS / "bonus_hybrid_heldout.csv", index=False)
print("Held-out (classical only):")
print(held_tab.to_string(index=False))

out = {"heldout": held_rows}
llm_file = RESULTS / f"c3_llm_answers_v1_{config.ROUTER_PROVIDER}.csv"
if llm_file.exists():
    llm = pd.read_csv(llm_file).set_index("complaint_id").loc[ev["complaint_id"], "llm_desk"].values
    ep, ec = conf_pred(ev["narrative"])
    ev_rows = []
    for t in THRESHOLDS:
        sure = ec >= t
        hyb = np.where(sure, ep, llm)
        ev_rows.append({"threshold": t, "llm_calls_of_40": int((~sure).sum()), **scores(ev["desk"], hyb)})
    ev_rows.append({"threshold": "classical only", "llm_calls_of_40": 0, **scores(ev["desk"], ep)})
    ev_rows.append({"threshold": "LLM only", "llm_calls_of_40": 40, **scores(ev["desk"], llm)})
    ev_tab = pd.DataFrame(ev_rows)
    ev_tab.to_csv(RESULTS / "bonus_hybrid_eval40.csv", index=False)
    out["eval40"] = ev_rows
    print("\nEval-40 (hybrid uses the C3 LLM answers; no new calls):")
    print(ev_tab.to_string(index=False))
else:
    print("\nRun c3_llm_router.py first to score the hybrid on the eval-40.")
save_json(out, "bonus_hybrid.json")
