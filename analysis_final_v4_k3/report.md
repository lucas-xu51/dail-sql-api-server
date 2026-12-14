# Final v4 Spider experiments

27 runs; 27,918 recorded question evaluations.

Accuracy counts generation failures as incorrect; no gold failures permitted. Main latency columns include successful generations including warm-up (as in evaluate_spider.py); profiling and tail latency below exclude original indices 0–4 (as in summarize_profile.py). SQL execution errors are included in timing if SQL was generated. No query-result execution time is included in response time.

| Model | Configuration | Correct / N | EX (%) | Mean (s) | Median (s) | Non-LLM (ms) | Warm p95 (s) | Exec errors | Gen errors |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-4o-mini | Direct | 761/1034 | 73.60 | 0.581 | 0.557 | 2.166 | 0.790 | 19 | 0 |
| gpt-4o-mini | Fixed-A | 783/1034 | 75.73 | 0.571 | 0.550 | 2.056 | 0.756 | 38 | 0 |
| gpt-4o-mini | Fixed-B | 770/1034 | 74.47 | 0.602 | 0.561 | 2.199 | 0.808 | 31 | 0 |
| gpt-4o-mini | Fixed-C | 788/1034 | 76.21 | 0.608 | 0.565 | 2.385 | 0.814 | 32 | 0 |
| gpt-4o-mini | Fixed-D | 770/1034 | 74.47 | 0.651 | 0.589 | 2.303 | 0.827 | 23 | 0 |
| gpt-4o-mini | Rules | 789/1034 | 76.31 | 0.673 | 0.579 | 6.297 | 1.441 | 3 | 0 |
| gpt-4o-mini | DAIL-S | 796/1034 | 76.98 | 0.717 | 0.682 | 65.789 | 0.974 | 36 | 0 |
| gpt-4o-mini | DAIL-N | 798/1034 | 77.18 | 0.691 | 0.658 | 70.908 | 0.920 | 37 | 0 |
| gpt-4o-mini | DAIL-CV | 792/1034 | 76.60 | 0.928 | 0.691 | 256.962 | 2.919 | 40 | 0 |
| gpt-4o-mini | Full-S | 816/1034 | 78.92 | 0.731 | 0.642 | 70.439 | 1.457 | 8 | 0 |
| gpt-4o-mini | Full-N | 818/1034 | 79.11 | 0.749 | 0.643 | 75.618 | 1.518 | 10 | 0 |
| gpt-4o-mini | Full-CV | 815/1034 | 78.82 | 1.009 | 0.670 | 354.970 | 3.718 | 9 | 0 |
| kimi-k2.6 | Direct | 831/1034 | 80.37 | 1.541 | 1.318 | 2.420 | 2.573 | 5 | 0 |
| kimi-k2.6 | Fixed-A | 870/1034 | 84.14 | 1.418 | 1.243 | 2.371 | 2.228 | 5 | 1 |
| kimi-k2.6 | Fixed-B | 856/1034 | 82.79 | 1.590 | 1.370 | 2.463 | 2.582 | 11 | 0 |
| kimi-k2.6 | Fixed-C | 860/1034 | 83.17 | 1.753 | 1.470 | 2.313 | 3.179 | 9 | 0 |
| kimi-k2.6 | Fixed-D | 844/1034 | 81.62 | 1.668 | 1.495 | 2.456 | 2.672 | 9 | 0 |
| kimi-k2.6 | Rules | 832/1034 | 80.46 | 1.789 | 1.373 | 7.900 | 4.200 | 4 | 0 |
| kimi-k2.6 | DAIL-S | 856/1034 | 82.79 | 1.518 | 1.258 | 68.890 | 2.606 | 14 | 0 |
| kimi-k2.6 | DAIL-N | 861/1034 | 83.27 | 1.353 | 1.161 | 70.501 | 2.280 | 10 | 0 |
| kimi-k2.6 | DAIL-CV | 861/1034 | 83.27 | 1.589 | 1.272 | 270.758 | 3.410 | 15 | 0 |
| kimi-k2.6 | Full-S | 862/1034 | 83.37 | 1.691 | 1.409 | 86.358 | 3.138 | 0 | 0 |
| kimi-k2.6 | Full-N | 866/1034 | 83.75 | 1.665 | 1.396 | 77.085 | 2.967 | 0 | 0 |
| kimi-k2.6 | Full-CV | 868/1034 | 83.95 | 1.874 | 1.512 | 266.915 | 4.152 | 0 | 0 |
| kimi-k3 | Direct | 834/1034 | 80.66 | 4.100 | 3.345 | 2.600 | 8.626 | 1 | 0 |
| kimi-k3 | Fixed-A | 860/1034 | 83.17 | 5.085 | 4.083 | 2.489 | 11.784 | 2 | 0 |
| kimi-k3 | Full-N | 862/1034 | 83.37 | 6.119 | 4.457 | 81.631 | 17.984 | 1 | 0 |

## Fixed-example sensitivity

| Model | Mean EX (%) | SD (pp) | Range (pp) | Gain vs Direct (pp) |
|---|---:|---:|---:|---:|
| gpt-4o-mini | 75.22 | 0.89 | 1.74 | 1.62 |
| kimi-k2.6 | 82.93 | 1.04 | 2.51 | 2.56 |

## Paired comparisons

Exact two-sided McNemar tests use matched binary execution outcomes on the same indices. Holm adjustment is reported within each named family and across the 64 primary cross-run comparisons (GPT-4o mini and Kimi K2.6 only). The intervals are unadjusted percentile intervals from 10,000 paired bootstrap replicates (seed 20261207); database-cluster bootstrap resamples whole databases, including all their questions, and uses the resulting question-weighted accuracy difference. The latter is a sensitivity analysis with only 20 clusters. These intervals and tests do not measure repeated-generation variability. Fixed-mean comparisons condition on the four chosen example sets and have bootstrap intervals but no McNemar test. Failure to reject is not equivalence. GPT-versus-Kimi comparisons also differ in provider.

| Comparison (candidate vs baseline) | Gain (pp) | Improved / regressed | McNemar p | Holm all p | DB-cluster 95% CI (pp) |
|---|---:|---:|---:|---:|---:|
| gpt-4o-mini: Rules vs Direct | +2.71 | 33/5 | 4.256e-06 | 0.0002213 | [0.10, 7.06] |
| gpt-4o-mini: Full-S vs DAIL-S | +1.93 | 26/6 | 0.0005351 | 0.02408 | [0.40, 4.01] |
| gpt-4o-mini: Full-N vs DAIL-N | +1.93 | 28/8 | 0.001193 | 0.04892 | [0.30, 4.33] |
| gpt-4o-mini: Full-CV vs DAIL-CV | +2.22 | 34/11 | 0.0008241 | 0.03532 | [0.10, 4.87] |
| gpt-4o-mini: DAIL-N vs DAIL-S | +0.19 | 15/13 | 0.8506 | 1 | [-0.72, 1.05] |
| gpt-4o-mini: DAIL-CV vs DAIL-N | -0.58 | 22/28 | 0.4799 | 1 | [-2.53, 1.11] |
| gpt-4o-mini: DAIL-CV vs DAIL-S | -0.39 | 30/34 | 0.708 | 1 | [-2.31, 1.78] |
| gpt-4o-mini: Full-N vs Full-S | +0.19 | 14/12 | 0.845 | 1 | [-0.55, 0.96] |
| gpt-4o-mini: Full-CV vs Full-N | -0.29 | 30/33 | 0.8013 | 1 | [-1.39, 0.87] |
| gpt-4o-mini: Full-CV vs Full-S | -0.10 | 34/35 | 1 | 1 | [-1.19, 1.08] |
| kimi-k2.6: Rules vs Direct | +0.10 | 27/26 | 1 | 1 | [-1.00, 1.38] |
| kimi-k2.6: Full-S vs DAIL-S | +0.58 | 24/18 | 0.4408 | 1 | [-0.89, 2.12] |
| kimi-k2.6: Full-N vs DAIL-N | +0.48 | 30/25 | 0.5901 | 1 | [-0.60, 1.68] |
| kimi-k2.6: Full-CV vs DAIL-CV | +0.68 | 25/18 | 0.3604 | 1 | [-0.68, 2.17] |
| kimi-k2.6: DAIL-N vs DAIL-S | +0.48 | 29/24 | 0.5831 | 1 | [-1.28, 2.37] |
| kimi-k2.6: DAIL-CV vs DAIL-N | +0.00 | 30/30 | 1 | 1 | [-1.38, 1.33] |
| kimi-k2.6: DAIL-CV vs DAIL-S | +0.48 | 34/29 | 0.6147 | 1 | [-0.92, 1.92] |
| kimi-k2.6: Full-N vs Full-S | +0.39 | 27/23 | 0.6718 | 1 | [-0.70, 1.56] |
| kimi-k2.6: Full-CV vs Full-N | +0.19 | 31/29 | 0.8974 | 1 | [-0.84, 1.25] |
| kimi-k2.6: Full-CV vs Full-S | +0.58 | 34/28 | 0.5258 | 1 | [-0.93, 2.21] |
| Direct: Kimi vs GPT | +6.77 | 115/45 | 2.978e-08 | 1.757e-06 | [1.19, 14.25] |
| Fixed-A: Kimi vs GPT | +8.41 | 114/27 | 6.399e-14 | 4.096e-12 | [5.48, 12.07] |
| Rules: Kimi vs GPT | +4.16 | 89/46 | 0.0002698 | 0.01295 | [1.29, 7.23] |
| DAIL-S: Kimi vs GPT | +5.80 | 100/40 | 4.143e-07 | 2.32e-05 | [2.07, 9.92] |
| DAIL-N: Kimi vs GPT | +6.09 | 98/35 | 4.292e-08 | 2.489e-06 | [2.34, 11.54] |
| DAIL-CV: Kimi vs GPT | +6.67 | 105/36 | 5.08e-09 | 3.048e-07 | [2.61, 11.20] |
| Full-S: Kimi vs GPT | +4.45 | 83/37 | 3.243e-05 | 0.001622 | [1.26, 7.68] |
| Full-N: Kimi vs GPT | +4.64 | 85/37 | 1.649e-05 | 0.000841 | [2.15, 7.35] |
| Full-CV: Kimi vs GPT | +5.13 | 90/37 | 2.872e-06 | 0.0001522 | [2.43, 7.84] |

## Supplementary Kimi K3 comparisons

These 9 matched tests form a separate Holm family; they do not alter the primary adjusted p-values. K3 is evaluated only on Direct, Fixed-A and Full-N. Confidence intervals are unadjusted. This is a supplementary evaluation, not a full third-model replication. Full-N vs Fixed-A compares the combined pipeline, not validation alone. K2.6 and K3 share a provider but inference settings, serving conditions and model behavior may differ.

| Comparison (candidate vs baseline) | Gain (pp) | Improved / regressed | McNemar p | Holm supplementary p | DB-cluster 95% CI (pp) |
|---|---:|---:|---:|---:|---:|
| kimi-k3 Direct vs gpt-4o-mini Direct | +7.06 | 108/35 | 7.381e-10 | 5.905e-09 | [2.88, 12.48] |
| kimi-k3 Fixed-A vs gpt-4o-mini Fixed-A | +7.45 | 111/34 | 9.888e-11 | 8.899e-10 | [2.85, 12.50] |
| kimi-k3 Full-N vs gpt-4o-mini Full-N | +4.26 | 81/37 | 6.292e-05 | 0.0004404 | [0.20, 8.43] |
| kimi-k3 Direct vs kimi-k2.6 Direct | +0.29 | 51/48 | 0.8408 | 1 | [-2.27, 2.74] |
| kimi-k3 Fixed-A vs kimi-k2.6 Fixed-A | -0.97 | 44/54 | 0.3634 | 1 | [-3.00, 0.97] |
| kimi-k3 Full-N vs kimi-k2.6 Full-N | -0.39 | 48/52 | 0.7644 | 1 | [-2.57, 1.70] |
| kimi-k3 Fixed-A vs kimi-k3 Direct | +2.51 | 46/20 | 0.001858 | 0.01115 | [0.84, 4.20] |
| kimi-k3 Full-N vs kimi-k3 Direct | +2.71 | 56/28 | 0.002985 | 0.01493 | [0.30, 5.33] |
| kimi-k3 Full-N vs kimi-k3 Fixed-A | +0.19 | 39/37 | 0.9088 | 1 | [-1.14, 1.49] |

### Matched configurations: latency and request usage

| Model | Config | EX (%) | Warm mean (s) | Warm median (s) | Warm p95 (s) | Warm p99 (s) | Non-LLM (ms) | LLM attempts/query | Total tokens/query (observed N) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-4o-mini | Direct | 73.60 | 0.581 | 0.557 | 0.790 | 0.914 | 2.166 | 1.000 | NA (0) |
| gpt-4o-mini | Fixed-A | 75.73 | 0.571 | 0.550 | 0.756 | 0.843 | 2.056 | 1.000 | NA (0) |
| gpt-4o-mini | Full-N | 79.11 | 0.749 | 0.643 | 1.518 | 2.260 | 75.618 | 1.103 | NA (0) |
| kimi-k2.6 | Direct | 80.37 | 1.543 | 1.320 | 2.573 | 4.283 | 2.420 | 1.000 | 166.5 (1034) |
| kimi-k2.6 | Fixed-A | 84.14 | 1.419 | 1.246 | 2.228 | 3.019 | 2.371 | 1.000 | 363.6 (1033) |
| kimi-k2.6 | Full-N | 83.75 | 1.668 | 1.399 | 2.967 | 5.237 | 77.085 | 1.038 | 342.0 (1034) |
| kimi-k3 | Direct | 80.66 | 4.105 | 3.353 | 8.626 | 14.391 | 2.600 | 1.000 | 340.8 (1034) |
| kimi-k3 | Fixed-A | 83.17 | 5.095 | 4.094 | 11.784 | 20.558 | 2.489 | 1.000 | 568.8 (1034) |
| kimi-k3 | Full-N | 83.37 | 6.138 | 4.479 | 17.984 | 30.168 | 81.631 | 1.032 | 549.3 (1034) |

## Validation within the same run

These results compare normalized initial SQL against final SQL in the actual validation run, not independently generated queries from another run. Missing initial responses/prompts are explicitly excluded from matched estimates. The normalization uses the logged first prompt (matched by question index and start time) and the extension’s SELECT completion rule. The original evaluator is used without SQL modifications beyond reproducing that rule. Changed SQL without a correction request can reflect deterministic validation/normalization, not an extra LLM call.

| Model | Configuration | Subset | Matched / N | Improved | Regressed | Net correct |
|---|---|---|---:|---:|---:|---:|
| gpt-4o-mini | Rules | all | 1034/1034 | 30 | 1 | 29 |
| gpt-4o-mini | Rules | correction_requested | 70/70 | 30 | 1 | 29 |
| gpt-4o-mini | Full-S | all | 1034/1034 | 22 | 0 | 22 |
| gpt-4o-mini | Full-S | correction_requested | 71/71 | 22 | 0 | 22 |
| gpt-4o-mini | Full-N | all | 1034/1034 | 23 | 0 | 23 |
| gpt-4o-mini | Full-N | correction_requested | 74/74 | 23 | 0 | 23 |
| gpt-4o-mini | Full-CV | all | 1034/1034 | 25 | 4 | 21 |
| gpt-4o-mini | Full-CV | correction_requested | 73/73 | 25 | 4 | 21 |
| kimi-k2.6 | Rules | all | 1034/1034 | 4 | 0 | 4 |
| kimi-k2.6 | Rules | correction_requested | 48/48 | 4 | 0 | 4 |
| kimi-k2.6 | Full-S | all | 1034/1034 | 9 | 2 | 7 |
| kimi-k2.6 | Full-S | correction_requested | 31/31 | 9 | 2 | 7 |
| kimi-k2.6 | Full-N | all | 1034/1034 | 5 | 2 | 3 |
| kimi-k2.6 | Full-N | correction_requested | 30/30 | 5 | 2 | 3 |
| kimi-k2.6 | Full-CV | all | 1034/1034 | 12 | 0 | 12 |
| kimi-k2.6 | Full-CV | correction_requested | 41/41 | 12 | 0 | 12 |
| kimi-k3 | Full-N | all | 1034/1034 | 7 | 3 | 4 |
| kimi-k3 | Full-N | correction_requested | 28/28 | 7 | 3 | 4 |

Within-run McNemar tests: Holm correction across the primary validation runs only; K3 Full-N is a separate supplementary family (one test).

| Model | Configuration | Gain (pp) | McNemar p | Holm p (within scope) |
|---|---|---:|---:|---:|
| gpt-4o-mini | Rules | +2.80 | 2.98e-08 | 2.384e-07 |
| gpt-4o-mini | Full-S | +2.13 | 4.768e-07 | 2.861e-06 |
| gpt-4o-mini | Full-N | +2.22 | 2.384e-07 | 1.669e-06 |
| gpt-4o-mini | Full-CV | +2.03 | 0.0001037 | 0.0005186 |
| kimi-k2.6 | Rules | +0.39 | 0.125 | 0.25 |
| kimi-k2.6 | Full-S | +0.68 | 0.06543 | 0.1963 |
| kimi-k2.6 | Full-N | +0.29 | 0.4531 | 0.4531 |
| kimi-k2.6 | Full-CV | +1.16 | 0.0004883 | 0.001953 |
| kimi-k3 | Full-N | +0.39 | 0.3438 | 0.3438 |

## Timing and interpretation

LLM attempts are logical generation attempts; HTTP attempts are only instrumented for Kimi. Token means and cache fractions use observed values only; missing values are not zero. Token totals may be incomplete if individual responses omit usage. Latency blocks are chronological and index gaps / time gaps may reflect interrupted runs. Observed latency and Pareto frontiers are descriptive, not causal; provider latency and query difficulty/order can vary. CV search timing is separate from generated-SQL execution. Database-cluster CIs do not establish generalizability to enterprise databases.

## Warnings and review items

- gpt-4o-mini Fixed-B: 579 archived errors; main results retained; latency can span sessions.
- gpt-4o-mini Fixed-C: 1034 archived errors; main results retained; latency can span sessions.
- gpt-4o-mini Fixed-D: 1034 archived errors; main results retained; latency can span sessions.
- kimi-k2.6 Fixed-A: generation error at index 731: Kimi API network: timeout of 180000ms exceeded
- kimi-k2.6 Fixed-C: 1 archived errors; main results retained; latency can span sessions.
- kimi-k3 Fixed-A: 1 archived errors; main results retained; latency can span sessions.
- 3 extension build identities across runs (see manifest.csv); confirm that only intended changes occurred (e.g., fixed-set UI or model configuration), with no changes to the evaluated algorithms.
- kimi-k2.6: logged kimi_thinking = disabled; compare model latency with inference settings in mind (see manifest.csv).
- kimi-k3: logged kimi_reasoning_effort = low; compare model latency with inference settings in mind (see manifest.csv).

See CSV outputs for detailed counts, profiling, p90/p95/p99, per-database results, request/token coverage, and initial/final SQL.
