# LLM task gate: critique

**Complaint 8347192.** The true desk is Cards. The v1 router said Other lending (wrong).
The customer opened an Affirm credit line at a merchant, the service was not delivered, and Affirm is still charging. The consumer filed it as a credit card / prepaid card product.

## Weaknesses

1. **Prompt: no rule for revolving credit lines that are not plastic cards.** The v1 desk guide says "Cards: credit cards and prepaid cards". It says "Other lending: payday, title, personal or advance loans". An Affirm "credit line" used at a merchant matches neither phrase. The model chose by the word "advance" or "financing" instead of by the kind of product.
2. **Response: the reason is invented, not taken from the text.** The response says "a merchant service **or advance**". The complaint never mentions an advance. The reason blends two desk descriptions into one sentence, so a reviewer can't see which words in the complaint decided the desk.
3. **Prompt: no rule for a charge for goods or services not received.** A disputed charge for a service never received is a classic card dispute (billing error / chargeback). The v1 prompt gives the model no hint that "charging for a service I did not receive" belongs with card disputes.

## What the corrected prompt (v2) changed

| Change in v2 | Fixes weakness |
|---|---|
| Rule 1: route by the product complained about | 1 |
| Rule 3: card charges, fees and card disputes go to Cards | 1, 3 |
| The reason must quote the words that decided the desk | 2 |

**Result:** v2 still said **Other lending**. Its reason now quotes the complaint ("affirm is charging for a service I did not receive … credit line application"), so the weakness in the response is fixed. The routing error is not.
This shows the real gap is a desk definition. Halden must decide whether buy-now-pay-later and merchant credit lines belong to Cards. A v3 prompt should name them under Cards ("including store, merchant and buy-now-pay-later credit lines, and disputes over charges for goods or services not received"). A prompt cannot fix a rule the business has not written down.
