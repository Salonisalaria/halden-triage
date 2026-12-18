"""B3: second prompt step. Takes a routed complaint and returns a holding reply as JSON with the
fields desk, reply, needs_human. Run on the eval-40 (desk = the v1 router's answer).
Calls: 40. A valid output = parses as a JSON object with exactly those three keys,
desk is one of the 8 desks, reply is a non-empty string, needs_human is a boolean.
"""
import json, re
import mlflow
import pandas as pd
import config
from llm import chat, calls_used
from common import DESKS, RESULTS, load_eval40, save_json, MLFLOW_URI, EXPERIMENT

SYSTEM = f"""You write the first holding reply to a customer complaint at Halden Credit.
The complaint has already been routed to a desk. Write a short, polite reply (2-4 sentences) that
acknowledges the issue, says which team has it, and says the customer will hear back. Do not promise
any outcome, refund or deadline, and do not ask for personal or account details.
Set needs_human to true if the complaint mentions fraud, identity theft, legal action, a regulator,
hardship, or an urgent loss of money or housing; otherwise false.

Return ONLY a JSON object with exactly these keys:
{{"desk": "<the desk given to you>", "reply": "<the reply>", "needs_human": true or false}}
Valid desks: {", ".join(DESKS)}."""


def validate(text):
    t = re.sub(r"```(json)?", "", text or "").strip()
    try:
        obj = json.loads(t)
    except json.JSONDecodeError:
        return False, "not JSON"
    if not isinstance(obj, dict) or set(obj) != {"desk", "reply", "needs_human"}:
        return False, f"wrong keys: {sorted(obj) if isinstance(obj, dict) else type(obj).__name__}"
    if obj["desk"] not in DESKS:
        return False, "desk not one of 8"
    if not isinstance(obj["reply"], str) or not obj["reply"].strip():
        return False, "empty reply"
    if not isinstance(obj["needs_human"], bool):
        return False, "needs_human not boolean"
    return True, "ok"


ans = pd.read_csv(RESULTS / f"c3_llm_answers_v1_{config.ROUTER_PROVIDER}.csv")
ev = load_eval40().set_index("complaint_id")
rows = []
for _, a in ans.iterrows():
    desk = a.llm_desk if a.llm_desk in DESKS else "Credit reporting"
    msgs = [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Desk: {desk}\n<complaint>\n{ev.loc[a.complaint_id, 'narrative']}\n</complaint>"}]
    raw = chat(msgs, task="b3_reply")
    ok, why = validate(raw)
    rows.append({"complaint_id": a.complaint_id, "desk_given": desk, "valid": ok, "why": why, "raw": raw})

out = pd.DataFrame(rows)
out.to_csv(RESULTS / "b3_replies.csv", index=False)
res = {"outputs": len(out), "valid": int(out.valid.sum()), "invalid": int((~out.valid).sum()),
       "invalid_reasons": out.loc[~out.valid, "why"].value_counts().to_dict()}
save_json(res, "b3_reply_validity.json")

mlflow.set_tracking_uri(MLFLOW_URI)
mlflow.set_experiment(EXPERIMENT)
with mlflow.start_run(run_name="llm_reply_step"):
    mlflow.set_tag("router", "llm_reply")
    mlflow.log_params({"provider": config.ROUTER_PROVIDER, "model": config.ROUTER_MODEL})
    mlflow.log_metrics({"valid_outputs": res["valid"], "invalid_outputs": res["invalid"]})
    mlflow.log_artifact(str(RESULTS / "b3_replies.csv"))
print(json.dumps(res, indent=2), f"\nLLM calls used so far: {calls_used()}")
