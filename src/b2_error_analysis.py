"""B2: error analysis on the winning classical router + leakage re-split.

1. From the held-out confusion matrix, find the three desk pairs confused most (both directions added).
2. Write five misrouted complaints per pair to results/b2_misroutes.md for reading.
3. Re-split so complaints sharing the same first 60 characters stay on one side, retrain the same
   settings, and log the grouped-split scores to MLflow.
"""
import itertools, textwrap
import joblib, mlflow
import pandas as pd
from common import (load_sample, stratified_split, grouped_split, scores, confusion_df, save_json,
                    RESULTS, DESKS, SEED, MLFLOW_URI, EXPERIMENT)
from c2_b1_classical import build, BASE, RUNS

best = joblib.load(RESULTS / "best_classical.joblib")
model, params, name = best["model"], best["params"], best["name"]

df = load_sample()
train, test = stratified_split(df)
test = test.copy()
test["pred"] = model.predict(test["narrative"])
cm = confusion_df(test["desk"], test["pred"]).values

pairs = []
for i, j in itertools.combinations(range(len(DESKS)), 2):
    pairs.append((int(cm[i, j] + cm[j, i]), DESKS[i], DESKS[j], int(cm[i, j]), int(cm[j, i])))
pairs.sort(reverse=True)
top3 = pairs[:3]

lines = [f"# B2 misroutes, model `{name}` on the stratified held-out split\n"]
for total, a, b, ab, ba in top3:
    lines.append(f"\n## {a} <-> {b}: {total} misroutes ({a}->{b}: {ab}, {b}->{a}: {ba})\n")
    wrong = test[((test.desk == a) & (test.pred == b)) | ((test.desk == b) & (test.pred == a))]
    for _, r in wrong.sample(n=min(5, len(wrong)), random_state=SEED).iterrows():
        text = textwrap.shorten(r.narrative, 700, placeholder=" ...")
        lines.append(f"- **id {r.complaint_id}** | true `{r.desk}` | predicted `{r.pred}` | product: {r['product']}\n\n  > {text}\n")
(RESULTS / "b2_misroutes.md").write_text("\n".join(lines))

# leakage: how many held-out complaints share an opening with a training complaint
train_open = set(train["narrative"].str[:60])
leaked = int(test["narrative"].str[:60].isin(train_open).sum())

# grouped re-split with the same settings (winner and baseline)
gtrain, gtest = grouped_split(df)
mlflow.set_tracking_uri(MLFLOW_URI)
mlflow.set_experiment(EXPERIMENT)
grouped = {}
for run_name, p in [(name, params), ("baseline", BASE)]:
    m = build(p).fit(gtrain["narrative"], gtrain["desk"])
    s = scores(gtest["desk"], m.predict(gtest["narrative"]))
    grouped[run_name] = s
    with mlflow.start_run(run_name=f"classical_{run_name}_grouped_split"):
        mlflow.set_tag("router", "classical")
        mlflow.set_tag("split", "grouped by first 60 chars")
        mlflow.log_params({k: str(v) for k, v in p.items()})
        mlflow.log_params({"split": "grouped 80/20 by first 60 chars", "seed": SEED})
        mlflow.log_metrics({f"heldout_{k}": v for k, v in s.items()})

import json
strat = json.load(open(RESULTS / "classical_runs.json"))
out = {
    "model": name,
    "top3_confused_pairs": [{"pair": [a, b], "total": t, f"{a}->{b}": ab, f"{b}->{a}": ba}
                            for t, a, b, ab, ba in top3],
    "test_complaints_sharing_opening_with_train": leaked,
    "stratified": {name: strat[name]["heldout"], "baseline": strat["baseline"]["heldout"]},
    "grouped": grouped,
    "grouped_split_sizes": {"train": len(gtrain), "test": len(gtest)},
}
save_json(out, "b2_error_analysis.json")
print(json.dumps(out, indent=2))
