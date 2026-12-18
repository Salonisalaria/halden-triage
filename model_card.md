# Model card: Halden desk router (classical, `b1_C_4`)

**What it is.** TF-IDF on words (unigrams, min_df 2, sublinear tf, 50k features) + multinomial logistic regression (C = 4).
It reads a complaint's free text and returns one of eight desks and a probability for each one.

**Intended use.** First-pass routing of written customer complaints to Halden's eight desks. The router's
desk is a suggestion that sets which queue the complaint enters first. Complaints whose top probability is below
0.7 (about 21% of traffic) should be flagged for a quick human check before they enter a queue.

**Data.** 20,000 CFPB complaints (Sep 2023 to Mar 2024) with narratives, mapped from 11 CFPB products to 8 desks.
Labels are the product the consumer chose when filing, not a reviewed routing decision, so some labels are noisy.
The desk mix is skewed: Credit reporting 60%, Other lending 1.5%. 85% of narratives contain the redaction token `XXXX`.
Trained on a stratified 80% (seed 42), tested on the other 20%.

**Metrics.**

| Set | Accuracy | Macro-F1 | Misroutes / 1,000 |
|---|---|---|---|
| Held-out, stratified split (4,000) | 0.866 | 0.743 | 134 |
| Held-out, grouped split (same first 60 characters kept together) | 0.878 | 0.737 | 122 |
| Eval-40 (5 per desk) | 0.725 | 0.730 | 275 |
| Drift window, Nov-Dec 2025 (2,000) | 0.822 | 0.698 | 178 |
| Baseline: always "Credit reporting" (held-out) | 0.604 | n/a | 396 |

Macro-F1 is the headline metric, because accuracy is mostly a score on the Credit reporting desk.

**Known failure modes.**
* **Small desks are found poorly.** Held-out recall: Other lending 0.24, Vehicle loan 0.51, Debt collection 0.68.
  Most of their misses land in Credit reporting, the biggest queue.
* **Credit reporting vs Debt collection** is the top confusion (186 of 536 held-out errors). A collection account on a
  credit report reads like both.
* **Cards vs Bank and transfers:** card fraud, account closures and bank names appear in both.
* **Template letters:** many complaints are copies of the same dispute letter. 940 held-out complaints share their first
  60 characters with a training complaint, so the stratified score is partly a memory test.
* **No defence against manipulation and no understanding of instructions.** It will not follow injected text, but anyone who
  learns which words push a desk can steer it.

**Must never be used for:** deciding whether a complaint is valid, its priority, its outcome or any compensation; judging
a customer; routing anything that is not a written consumer complaint (phone transcripts, letters from regulators,
internal emails); or as the only control for complaints that mention fraud, identity theft or legal action.

**Drift finding (A3).** On Nov-Dec 2025 complaints the router is clearly worse: accuracy 0.866 to 0.822, macro-F1 0.743 to
0.698, misroutes 134 to 178 per 1,000 (+33%). The desk mix moved (Bank and transfers 9.9% to 14.4%, Debt collection
11.0% to 13.5%, Credit reporting 60.4% to 53.6%), narratives got longer (median 776 to 965 characters), and recall fell
most on Student loan (0.85 to 0.59) and Debt collection (0.68 to 0.54). Retraining on recent complaints is due.

**What I would monitor every week.** Desk mix of predictions vs. the desk the complaint finally closed in; macro-F1 and
per-desk recall on a hand-labelled weekly sample of 50; share of complaints below the 0.7 confidence threshold; share
re-routed by staff per desk; median narrative length. Alert if misroutes go above 160 per 1,000 or any desk's recall drops
by 0.10.
