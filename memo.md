# Halden Credit: which router should sort the complaints?

## Situation
Halden's coordinator reads every complaint and sends it to one of eight desks. A complaint at the wrong desk waits
to be re-routed while the response clock keeps running. I tested three things:
- whether a router can do this first pass,
- whether a trained classifier or an LLM does it better,
- what it costs to run each one.

## What I built
- **Classical router:** TF-IDF + logistic regression, trained on 16,000 real CFPB complaints (stratified 80/20 split,
  seed 42). Tuned in four MLflow runs that each change one setting.
- **LLM router:** Gemini Flash-Lite reads one complaint and returns a desk and a reason as JSON. Scored on my
  personal eval-40 (5 complaints per desk).
- **Prepared but not yet run:** a JSON holding-reply step, six injection attacks and two guardrails. They didn't fit in
  the free-tier call budget before the deadline.

## Results

| Router | Eval set | Accuracy | Macro-F1 | Misroutes / 1,000 |
|---|---|---|---|---|
| Classical (C = 4) | Held-out, 4,000 | 0.866 | 0.743 | 134 |
| Classical (C = 4) | Eval-40 | 0.725 | 0.730 | 275 |
| LLM (Gemini Flash-Lite, prompt v1) | Eval-40 | **0.900** | **0.900** | **100** |
| Hybrid: classical if ≥ 0.7 sure, else LLM | Eval-40 | 0.875 | 0.877 | 125 |

**Reading accuracy.**
- Always answering "Credit reporting" already scores 0.604 on the held-out data, because 60% of complaints are credit
  reporting. So 0.866 is only 26 points above doing nothing.
- On the eval-40, where every desk counts equally, the classical router falls to 0.725.
- That's why I chose models by macro-F1.

**Business observation.** On the same 40 complaints, the LLM misroutes 100 per 1,000 against 275 for the classical
router. That's 175 fewer complaints per 1,000 waiting in the re-route queue. Most of the gain is on the small desks
that the classical router sends into Credit reporting.

**Error analysis.** The classical router confuses three desk pairs most:
- **Credit reporting vs Debt collection (186 errors):** a collection account on a credit report is written in the same
  FCRA dispute language either way.
- **Credit reporting vs Cards (79 errors):** card complaints about late marks or hard inquiries talk about the report,
  not the card.
- **Cards vs Bank and transfers (61 errors):** card fraud and account closures share words like "charge",
  "fraudulent" and bank names.

Its recall on Other lending is only 0.24.

**Leakage.** 940 test complaints shared their first 60 characters with a training complaint, mostly template dispute
letters. With those openings kept on one side of the split, macro-F1 fell from 0.743 to 0.737. Accuracy rose to
0.878, but only because the grouped test set held more credit reporting. So the first split was slightly optimistic.

**LLM errors (4 of 40).**
- **8347192 (Affirm credit line, true desk Cards):** sent to Other lending. This is the gate case.
- **8236620 (Bank and transfers):** a fraud charge sent to Cards.
- **8067742 (Credit reporting):** a data breach at a mortgage servicer sent to Mortgage.
- **8376071 (Debt collection):** fraudulent accounts on a credit report sent to Credit reporting.

Two of these four mirror the classical router's confused pairs.

## What I would deploy
The **hybrid**:
- The classical router answers when it's at least 70% sure. On the held-out set it's right 93.8% of the time there.
- The other 21% go to the LLM. They hold 64% of the classical router's errors.
- On the eval-40 this scored 0.875, close to the LLM's 0.900, with **half the LLM calls** (20 of 40).
- It keeps working on the free daily request limit.

**What would change my mind:** if the attack tests show an attack success rate above 0% even after both guardrails,
I'd go back to the classical router alone. It's worse at routing but can't be instructed. If the LLM's daily limit or
cost stops mattering, the LLM alone is about 2.5 points more accurate.

**Who is hurt when it fails:** customers whose complaint sits between two products, such as a buy-now-pay-later line,
a collection account on a credit report, or a debit vs credit card dispute. Misrouted debt collection and other
lending complaints usually land in the credit reporting queue, the longest one.

## Risks
- **Prompt injection is untested.** Six attack complaints and both guardrails are written (`attacks/`,
  `src/a1_a2_attacks.py`) but weren't run before the deadline. The LLM must not go live until they are.
- **Drift:** on Nov to Dec 2025 complaints, the classical router's misroutes rose from 134 to 178 per 1,000, and Student
  loan recall fell from 0.85 to 0.59.
- **Small evaluation:** the eval-40 is only 40 complaints, so one complaint is 2.5 points. The LLM's lead
  (7 complaints) is real but rough.
- **Unwritten desk rules:** the gate case shows some errors come from rules Halden never wrote down. Does
  buy-now-pay-later belong to Cards or Other lending? A better prompt can't fix that.
- **Labels:** the label is the product the consumer picked, so some "errors" are label noise.

## What I would monitor
Every week:
- macro-F1 and per-desk recall on 50 hand-checked complaints
- the share of complaints staff re-route, per desk
- the share of complaints sent to the LLM
- LLM calls and errors per day against the provider limit
- the predicted desk mix against last month

Retrain the classical router when misroutes pass 160 per 1,000 or any desk's recall drops by 0.10.
