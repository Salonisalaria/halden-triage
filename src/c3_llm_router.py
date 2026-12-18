"""C3: run the v1 LLM router ONCE on the personal eval-40 and log prompt, 40 answers and accuracy.

Calls: 40 (cached, so re-running costs nothing).
Use --prompt v2 to score the corrected gate prompt on the same 40 (optional, 40 more calls).
"""
import argparse, json
import mlflow
import pandas as pd
import config
from llm import chat, calls_used
from router_prompts import messages_v1, messages_v2, SYSTEM_V1, SYSTEM_V2, parse_desk, parse_desk as _p
from common import load_eval40, scores, confusion_df, save_json, RESULTS, MLFLOW_URI, EXPERIMENT

ap = argparse.ArgumentParser()
ap.add_argument("--prompt", default="v1", choices=["v1", "v2"])
ap.add_argument("--provider", default=config.ROUTER_PROVIDER)
ap.add_argument("--model", default=config.ROUTER_MODEL)
args = ap.parse_args()

build, system = (messages_v1, SYSTEM_V1) if args.prompt == "v1" else (messages_v2, SYSTEM_V2)
ev = load_eval40()
rows = []
for i, r in ev.iterrows():
    raw = chat(build(r.narrative), provider=args.provider, model=args.model, task=f"c3_{args.prompt}")
    desk, reason = parse_desk(raw)
    rows.append({"complaint_id": r.complaint_id, "true_desk": r.desk, "llm_desk": desk,
                 "correct": desk == r.desk, "reason": reason, "raw_response": raw})
    print(f"{i+1:2d}/40 true={r.desk:18s} llm={desk:18s} {'OK' if desk == r.desk else 'WRONG'}")

out = pd.DataFrame(rows)
tag = f"{args.prompt}_{args.provider}"
out.to_csv(RESULTS / f"c3_llm_answers_{tag}.csv", index=False)
s = scores(out["true_desk"], out["llm_desk"])
s["unparseable"] = int((out["llm_desk"] == "UNPARSEABLE").sum())
(RESULTS / f"llm_prompt_{args.prompt}.txt").write_text(system)

mlflow.set_tracking_uri(MLFLOW_URI)
mlflow.set_experiment(EXPERIMENT)
with mlflow.start_run(run_name=f"llm_router_{tag}"):
    mlflow.set_tag("router", "llm")
    mlflow.log_params({"provider": args.provider, "model": args.model, "prompt_version": args.prompt,
                       "temperature": config.TEMPERATURE, "eval_set": "eval-40",
                       "mapping_rule": "router_prompts.parse_desk"})
    mlflow.log_metrics({f"eval40_{k}": v for k, v in s.items()})
    mlflow.log_artifact(str(RESULTS / f"llm_prompt_{args.prompt}.txt"))
    mlflow.log_artifact(str(RESULTS / f"c3_llm_answers_{tag}.csv"))
    cm = confusion_df(out["true_desk"], out["llm_desk"])
    cm.to_csv(RESULTS / f"confusion_llm_{tag}.csv")
    mlflow.log_artifact(str(RESULTS / f"confusion_llm_{tag}.csv"))

save_json(s, f"c3_llm_scores_{tag}.json")
print(json.dumps(s, indent=2), f"\nLLM calls used so far: {calls_used()}")
