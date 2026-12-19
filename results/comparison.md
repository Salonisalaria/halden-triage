| router                                    | eval set               |   accuracy |   macro_f1 |   misroutes_per_1000 |
|:------------------------------------------|:-----------------------|-----------:|-----------:|---------------------:|
| Classical TF-IDF + LR (b1_C_4)            | held-out split (4,000) |      0.866 |     0.7425 |                  134 |
| Classical TF-IDF + LR (b1_C_4)            | eval-40                |      0.725 |     0.7303 |                  275 |
| LLM (gemini-flash-lite-latest, prompt v1) | eval-40                |      0.9   |     0.8995 |                  100 |
| Always 'Credit reporting'                 | eval-40 (5 per desk)   |      0.125 |     0.0278 |                  875 |
