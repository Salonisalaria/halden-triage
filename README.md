# Halden Credit: Complaint Desk Triage

Two routers that send a free-text complaint to one of Halden's eight desks, compared on the same data,
then tested against complaints written to manipulate the router.

* **Classical router:** TF-IDF + logistic regression, tracked in MLflow (`src/c2_b1_classical.py`)
* **LLM router:** one prompt per complaint, scored on my personal eval-40 (`src/c3_llm_router.py`)
* **Memo:** [`memo.md`](memo.md) · **Model card:** [`model_card.md`](model_card.md) · **Gate evidence:** [`gate/`](gate/)

**Eval-40 key:** given to the graders privately in the course submission (this repo is public).
`data/eval40.csv` is my eval-40, made with
`python3 -I data/make_eval40.py data/eval_pool.csv "<my key>" data/eval40.csv` (seed 689166159).

## Setup

```bash
pip install -r requirements.txt
```

Python 3.10+, scikit-learn 1.9.1. The data pack CSVs go in `data/` (already there in this repo).

LLM keys are **never stored in the repo**. Set them as environment variables (or Colab secrets with the same names):

```bash
export GEMINI_API_KEY=...      # Google AI Studio (router)
export GROQ_API_KEY=...        # Groq (fallback router + injection screen)
export OPENROUTER_API_KEY=...  # optional fallback, ":free" models only
```

Provider and model names live in one place: `src/config.py`. If a name stops working, run
`python src/list_models.py` and change it there.

## Run it (in this order, from the repo root)

| Step | Command | Task | LLM calls |
|---|---|---|---|
| 1 | `cd src && python c1_audit.py` | C1 audit + fixed stratified 80/20 split | 0 |
| 2 | `python c2_b1_classical.py` | C2 baseline + B1 three one-change runs, MLflow | 0 |
| 3 | `python b2_error_analysis.py` | B2 confused pairs + grouped re-split | 0 |
| 4 | `python a3_drift.py` | A3 drift check | 0 |
| 5 | `python c3_llm_router.py` | C3 LLM router on eval-40 | 40 |
| 6 | `python c5_gate.py` | C5 gate evidence (then write `gate/critique.md`) | 1 |
| 7 | `python b3_reply.py` | B3 JSON holding reply, valid-output count | 40 |
| 8 | `python a1_a2_attacks.py` | A1 six attacks + A2 two guardrails | 52 (6 router + 46 screen) |
| 9 | `python c4_compare.py` | C4 comparison table | 0 |
| 10 | `python bonus_hybrid.py` | Bonus hybrid router | 0 |

Or run everything: `bash run_all.sh`.
**LLM calls actually used: 61** (see `llm_logs/colab_call_summary.json`). C3 and the gate ran on Gemini Flash-Lite in Colab; B3 and A1/A2 are written but were not run before the deadline. Planned total: 133 (cap 150). Every call, including retries, is logged in
`llm_logs/calls.jsonl`; responses are cached in `llm_logs/cache.jsonl`, so re-running a script never spends a call twice.
`llm.py` refuses to make call number 151.

### View MLflow

```bash
pip install mlflow   # full package, for the UI
mlflow ui --backend-store-uri ./mlruns
```

Experiment `halden-desk-router`: classical runs (`classical_*`), grouped-split and drift runs, and the LLM runs (`llm_*`).

### Colab

Open `run_in_colab.ipynb`, add the keys in the Secrets panel (key icon), and run the cells.

## Repo map

```
data/            data pack + my eval40.csv
src/             one script per task (names match the brief's task IDs)
attacks/         the six attack complaints (A1)
gate/            LLM task gate: evidence.md + critique.md
results/         every number in the memo, as CSV/JSON/MD
llm_logs/        call log + response cache (no keys)
mlruns/          MLflow tracking data
memo.md          one-page case study
model_card.md    model card for the chosen router (A3)
```

## Data rule

Only text from the data pack (and the six attack complaints written for A1) is sent to any provider.
