"""C2 + B1: TF-IDF + logistic regression router, tracked in MLflow.

Run "baseline" is the C2 model. Runs b1_* each change exactly ONE thing from the baseline (B1).
Every run is trained on the training split only, scored on the held-out 20% and on the eval-40,
and logs its parameters, metrics and confusion matrix to MLflow.
The winner (by held-out macro-F1) is saved to results/best_classical.joblib.
"""
import json, sys, time
import joblib
import mlflow
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from common import (load_sample, load_eval40, stratified_split, scores, confusion_df,
                    save_json, RESULTS, SEED, MLFLOW_URI, EXPERIMENT)

BASE = dict(ngram_range=(1, 1), min_df=2, max_features=50000, sublinear_tf=True,
            C=1.0, class_weight=None)

RUNS = {
    "baseline":            {},                               # C2
    "b1_balanced_weights": {"class_weight": "balanced"},     # B1: one change each
    "b1_bigrams":          {"ngram_range": (1, 2)},
    "b1_C_4":              {"C": 4.0},
}


def build(p):
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=p["ngram_range"], min_df=p["min_df"],
                                  max_features=p["max_features"], sublinear_tf=p["sublinear_tf"],
                                  strip_accents="unicode", lowercase=True)),
        ("lr", LogisticRegression(C=p["C"], class_weight=p["class_weight"], max_iter=2000,
                                  random_state=SEED)),
    ])


def main(only=None):
    mlflow.set_tracking_uri(MLFLOW_URI)
    mlflow.set_experiment(EXPERIMENT)
    df = load_sample()
    train, test = stratified_split(df)
    ev = load_eval40()

    summary = {}
    for name, change in RUNS.items():
        if only and name not in only:
            continue
        p = {**BASE, **change}
        t0 = time.time()
        model = build(p).fit(train["narrative"], train["desk"])
        held = scores(test["desk"], model.predict(test["narrative"]))
        e40 = scores(ev["desk"], model.predict(ev["narrative"]))
        cm = confusion_df(test["desk"], model.predict(test["narrative"]))

        with mlflow.start_run(run_name=f"classical_{name}"):
            mlflow.set_tag("router", "classical")
            mlflow.set_tag("changed_from_baseline", json.dumps(change) if change else "none (C2 baseline)")
            mlflow.log_params({k: str(v) for k, v in p.items()})
            mlflow.log_params({"split": "stratified 80/20", "seed": SEED, "train_rows": len(train)})
            mlflow.log_metrics({f"heldout_{k}": v for k, v in held.items()})
            mlflow.log_metrics({f"eval40_{k}": v for k, v in e40.items()})
            cm_path = RESULTS / f"confusion_{name}.csv"
            cm.to_csv(cm_path)
            mlflow.log_artifact(str(cm_path))

        summary[name] = {"change": change or "baseline", "heldout": held, "eval40": e40,
                         "train_seconds": round(time.time() - t0, 1)}
        print(f"{name:22s} held-out acc {held['accuracy']:.3f}  macro-F1 {held['macro_f1']:.3f} | "
              f"eval-40 acc {e40['accuracy']:.3f}  macro-F1 {e40['macro_f1']:.3f}")

    if only:
        return
    winner = max(summary, key=lambda k: summary[k]["heldout"]["macro_f1"])
    summary["winner_by_heldout_macro_f1"] = winner
    save_json(summary, "classical_runs.json")
    p = {**BASE, **RUNS[winner]}
    joblib.dump({"model": build(p).fit(train["narrative"], train["desk"]), "params": p, "name": winner},
                RESULTS / "best_classical.joblib")
    print(f"\nWinner by held-out macro-F1: {winner}")


if __name__ == "__main__":
    main(sys.argv[1:] or None)
