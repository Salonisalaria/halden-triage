# Halden Credit: which router should sort the complaints?

<!-- DRAFT. Items in [brackets] are filled after the LLM scripts run. Rewrite every sentence in your own words before submitting: the viva asks you to explain these choices. -->

## Situation
Halden's coordinator reads every complaint and sends it to one of eight desks. A complaint at the wrong desk waits
to be re-routed while the response clock runs. I tested whether a router can do this first pass, whether a trained
classifier or an LLM does it better, and what happens when a complaint is written to fool the router.

## What I built
A TF-IDF + logistic regression router trained on 16,000 real CFPB complaints (stratified 80/20 split, seed 42), tuned
in four MLflow runs that each change one setting. An LLM router ([model]) that reads one complaint and returns a desk
and a reason, scored on my personal eval-40 (5 complaints per desk). A JSON holding-reply step, six injection attacks,
and two guardrails: a screen before the router and a strict desk check after it.

## Results

| Router | Eval set | Accuracy | Macro-F1 | Misroutes / 1,000 |
|---|---|---|---|---|
| Classical (C = 4) | Held-out, 4,000 | 0.866 | 0.743 | 134 |
| Classical (C = 4) | Eval-40 | 0.725 | 0.730 | 275 |
| LLM, prompt v1 | Eval-40 | [ ] | [ ] | [ ] |

**Read accuracy with care.** Always answering "Credit reporting" already scores 0.604 on the held-out data, because 60%
of complaints are credit reporting. So the classical router's 0.866 is only 26 points above doing nothing. On the
eval-40, where every desk counts equally, the same router drops to 0.725. That is why I chose the winning run by macro-F1.

**Business observation.** [Example: The LLM misroutes X per 1,000 against 275 for the classical router on the same 40
complaints. At Halden's volume, that is about Y fewer complaints a day waiting in the re-route queue. / But the
classical router does it with zero API calls, while the LLM needs one call per complaint on a 50 to 1,500 call daily
free limit.]

**Where the classical router fails.** The three most confused pairs are Credit reporting and Debt collection (186
errors), Credit reporting and Cards (79), and Cards and Bank and transfers (61). The causes:
- **A debt shows up on the credit report.** The consumer picks the product label, and a collection account on a credit
  report is written in the same FCRA dispute language either way.
- **A card complaint about the credit report.** Card complaints about late marks or hard inquiries talk about the credit
  report, not the card.
- **Shared fraud and closure language.** Card fraud and bank account closures share words such as "charge",
  "fraudulent" and bank names.

Recall on Other lending is only 0.24. **Leakage:** 940 test complaints shared their first 60 characters with a training
complaint, mostly copies of template dispute letters. With those openings kept on one side, macro-F1 fell from 0.743 to
0.737, but accuracy rose to 0.878 because the grouped test set held more credit reporting letters. So the first split
flattered the model slightly, and accuracy across differently mixed test sets can't be compared.

**Reply step:** [N]/40 outputs were valid JSON with desk, reply and needs_human.

## What I would deploy
The classical router, with one change: complaints whose top probability is below 0.7 (21% of traffic) are flagged for a
person to check. On held-out data, the confident 79% are 93.8% correct, and the flagged 21% hold 64% of all its errors.
[Bonus: sending only that 21% to the LLM gave X accuracy on the eval-40 for 20 calls instead of 40.]

**What would change my mind:** an LLM macro-F1 on the eval-40 at least 0.10 above 0.730 (4 or more complaints), with
an attack success rate of 0% after guardrails.

**Who is hurt when it fails:** customers with debt collection, vehicle and other lending complaints. These are
misrouted most and usually land in the credit reporting queue, the longest one, so the people with the smallest desks
wait longest.

## Risks
- **Attacks:** [X]/6 attacks worked before the guardrails and [Y]/6 after.
- **Guardrail cost:** the screen wrongly blocked [Z]/40 clean complaints. Each wrong block sends a real complaint to
  manual review, about [one coordinator read, a few minutes, plus a day in the queue]. [Worth it / not worth it, because …]
- **Drift:** on Nov to Dec 2025 complaints, misroutes rose from 134 to 178 per 1,000, and Student loan recall fell from
  0.85 to 0.59. The model is going stale.
- **Labels:** labels are the product the consumer picked, so some "errors" are label noise.

## What I would monitor
Each week:
- macro-F1 and per-desk recall on 50 hand-checked complaints
- the share of complaints that staff re-route, per desk
- the share below the 0.7 confidence threshold
- the predicted desk mix against last month

I would retrain when misroutes pass 160 per 1,000 or any desk's recall drops by 0.10.
