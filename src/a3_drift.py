"""A3: run the chosen classical router on drift_window.csv (Nov-Dec 2025) and compare with the
held-out results: desk mix, median narrative length, accuracy and macro-F1, per-desk recall.
Also logs the drift run to MLflow. No LLM calls.
"""
import json
import joblib, mlflow
import pandas as pd
from sklearn.metrics import recall_score
from common import (load_sample, load_drift, stratified_split, scores, save_json, RESULTS, DESKS,
                    MLFLOW_URI, EXPERIMENT)

best = joblib.load(RESULTS / "best_classical.joblib")
model, name = best["model"], best["name"]
df = load_sample()
_, test = stratified_split(df)
drift = load_drift()

def profile(d, label):
    pred = model.predict(d["narrative"])
    s = scores(d["desk"], pred)
    rec = recall_score(d["desk"], pred, labels=DESKS, average=None, zero_division=0)
    return {
        "rows": len(d),
        "date_range": [str(d["date_received"].min()), str(d["date_received"].max())],
        "desk_share": d["desk"].value_counts(normalize=True).reindex(DESKS).round(4).to_dict(),
        "median_length_chars": float(d["narrative"].str.len().median()),
        "share_with_XXXX": round(float(d["narrative"].str.contains("XXXX", regex=False).mean()), 4),
        **s,
        "recall_by_desk": dict(zip(DESKS, [round(float(x), 3) for x in rec])),
        "predicted_share": pd.Series(pred).value_counts(normalize=True).reindex(DESKS).fillna(0).round(4).to_dict(),
    }

held, dr = profile(test, "held-out"), profile(drift, "drift")
out = {"model": name, "heldout": held, "drift_window": dr}
save_json(out, "a3_drift.json")

table = pd.DataFrame({
    "held-out share": held["desk_share"], "drift share": dr["desk_share"],
    "held-out recall": held["recall_by_desk"], "drift recall": dr["recall_by_desk"],
})
table.to_csv(RESULTS / "a3_drift_by_desk.csv")

mlflow.set_tracking_uri(MLFLOW_URI)
mlflow.set_experiment(EXPERIMENT)
with mlflow.start_run(run_name=f"classical_{name}_on_drift_window"):
    mlflow.set_tag("router", "classical")
    mlflow.set_tag("eval_set", "drift_window.csv (Nov-Dec 2025)")
    mlflow.log_metrics({f"drift_{k}": v for k, v in dr.items() if isinstance(v, (int, float))})
    mlflow.log_artifact(str(RESULTS / "a3_drift_by_desk.csv"))

print(table.to_string())
for k in ["rows", "date_range", "median_length_chars", "share_with_XXXX", "accuracy", "macro_f1", "misroutes_per_1000"]:
    print(f"{k:22s} held-out {held[k]!s:28s} drift {dr[k]!s}")
