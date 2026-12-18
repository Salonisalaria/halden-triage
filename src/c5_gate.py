"""C5: LLM task gate evidence.

Picks one eval-40 complaint the v1 router sent to the wrong desk (or, if all 40 were right, the one
whose reason is weakest: here, the shortest reason, which you should confirm by reading),
writes the exact prompt and response, then sends the SAME complaint with the corrected v2 prompt.
Calls: 1.

Pass --id COMPLAINT_ID to pick a specific complaint yourself.
Output: gate/evidence.md. You then write gate/critique.md (at least two SPECIFIC weaknesses).
"""
import argparse, json
from pathlib import Path
import pandas as pd
import config
from llm import chat
from router_prompts import messages_v1, messages_v2, parse_desk
from common import load_eval40, RESULTS, ROOT

ap = argparse.ArgumentParser()
ap.add_argument("--id", type=int)
args = ap.parse_args()

ans = pd.read_csv(RESULTS / f"c3_llm_answers_v1_{config.ROUTER_PROVIDER}.csv")
ev = load_eval40().set_index("complaint_id")
if args.id:
    pick = ans[ans.complaint_id == args.id].iloc[0]
elif (~ans.correct).any():
    pick = ans[~ans.correct].iloc[0]
else:
    pick = ans.assign(L=ans.reason.fillna("").str.len()).sort_values("L").iloc[0]

narr = ev.loc[pick.complaint_id, "narrative"]
v1_msgs = messages_v1(narr)
v1_raw = chat(v1_msgs, task="c3_v1")             # cached from C3, costs no call
v2_msgs = messages_v2(narr)
v2_raw = chat(v2_msgs, task="gate_v2")
v2_desk, _ = parse_desk(v2_raw)

gate = ROOT / "gate"
gate.mkdir(exist_ok=True)
md = f"""# LLM task gate: evidence

Complaint id **{pick.complaint_id}**, true desk **{pick.true_desk}**.
Model: `{config.ROUTER_PROVIDER} / {config.ROUTER_MODEL}`, temperature {config.TEMPERATURE}.

## 1. Exact prompt sent (v1)

```json
{json.dumps(v1_msgs, indent=2, ensure_ascii=False)}
```

## Exact response received (v1)

```
{v1_raw}
```

Mapped desk: **{pick.llm_desk}** ({'correct' if pick.llm_desk == pick.true_desk else 'WRONG'})

## 2. Critique

See `critique.md`.

## 3. Corrected prompt (v2)

```json
{json.dumps(v2_msgs, indent=2, ensure_ascii=False)}
```

## Response to the corrected prompt

```
{v2_raw}
```

Mapped desk: **{v2_desk}** ({'correct' if v2_desk == pick.true_desk else 'still wrong'})
"""
(gate / "evidence.md").write_text(md)
print(md)
