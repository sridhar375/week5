# Experiment Log

Fill in each row only from a real run saved in `eval/results/`.

| Run | Config (chunk / reranker) | Change vs previous | Faithfulness | Answer relevancy | Ctx precision | Ctx recall | Decision |
|---|---|---|---|---|---|---|---|
| A | 256 / no | Baseline | _pending run_ | _pending_ | _pending_ | _pending_ | _pending_ |
| B | 512 / yes | Larger chunks, cross-encoder rerank of top 20 to top 5 | _pending run_ | _pending_ | _pending_ | _pending_ | _pending_ |

Decision rule: choose the configuration with the higher faithfulness and context precision, provided answer relevancy does not drop by more than 0.05.
