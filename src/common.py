"""Shared paths, constants and helpers for the Halden Credit triage project."""
from pathlib import Path
import json, os
os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")  # newer MLflow refuses ./mlruns otherwise
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)

SEED = 42                       # one fixed seed for every split and model
TEST_SIZE = 0.20
DESKS = ["Credit reporting", "Debt collection", "Cards", "Bank and transfers",
         "Mortgage", "Student loan", "Vehicle loan", "Other lending"]

MLFLOW_URI = f"file:{ROOT / 'mlruns'}"
EXPERIMENT = "halden-desk-router"


def load_sample():
    return pd.read_csv(DATA / "halden_sample.csv")


def load_eval40():
    return pd.read_csv(DATA / "eval40.csv")


def load_drift():
    return pd.read_csv(DATA / "drift_window.csv")


def stratified_split(df):
    from sklearn.model_selection import train_test_split
    return train_test_split(df, test_size=TEST_SIZE, random_state=SEED, stratify=df["desk"])


def grouped_split(df):
    """80/20 split where complaints sharing the same first 60 characters stay on the same side."""
    from sklearn.model_selection import GroupShuffleSplit
    groups = df["narrative"].str[:60]
    gss = GroupShuffleSplit(n_splits=1, test_size=TEST_SIZE, random_state=SEED)
    tr, te = next(gss.split(df, df["desk"], groups))
    return df.iloc[tr], df.iloc[te]


def scores(y_true, y_pred):
    acc = accuracy_score(y_true, y_pred)
    return {
        "accuracy": round(float(acc), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, labels=DESKS, average="macro", zero_division=0)), 4),
        "misroutes_per_1000": round(float((1 - acc) * 1000), 1),
    }


def confusion_df(y_true, y_pred):
    return pd.DataFrame(confusion_matrix(y_true, y_pred, labels=DESKS),
                        index=[f"true: {d}" for d in DESKS], columns=DESKS)


def save_json(obj, name):
    with open(RESULTS / name, "w") as f:
        json.dump(obj, f, indent=2)
