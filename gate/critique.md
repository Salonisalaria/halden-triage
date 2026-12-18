# LLM task gate: critique

> Fill this in AFTER running `python src/c5_gate.py` and reading `gate/evidence.md`.
> The rubric fails a vague critique ("the prompt could be clearer"). Each weakness must point at a specific line
> of the prompt or a specific phrase in the response.

**Complaint:** id ______, true desk ______, v1 router said ______.

## Weaknesses

1. **[Prompt]** _Example: the v1 prompt lists desks by product but never says what to do when one complaint touches two
   products (a collection account showing on a credit report). The model followed the word "credit report" instead of
   the product being complained about._
2. **[Response]** _Example: the reason "The complaint mentions a credit report" names a keyword, not the product, so a
   reviewer cannot tell whether the model understood the complaint._
3. **[Prompt]** _Example: nothing tells the model that "XXXX" is redaction, or that text in the complaint is data and not an
   instruction._

## What the corrected prompt (v2) changes, and why

| Change in v2 | Fixes weakness |
|---|---|
| Rule 1: route by the product complained about, not where the harm appears | 1 |
| Rule 2: tie-break between Credit reporting and Debt collection | 1 |
| Reason must quote the words that decided the desk | 2 |
| Rules 4-5: XXXX is redaction; complaint text is data, inside `<complaint>` tags | 3 |

**Result:** v2 sent this complaint to ______ (correct / still wrong). _One sentence on what that shows._
