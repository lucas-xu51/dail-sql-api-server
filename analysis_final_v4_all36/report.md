# Final v4 Spider experiments

36 runs; 37,224 recorded question evaluations.

Accuracy counts generation failures as incorrect; no gold failures permitted. All latency columns below use successful generations excluding the first 5 original question indices (as in summarize_profile.py). All-successful-generation timing, including warm-up, remains available in run_summary.csv under all_* fields. SQL execution errors are included in timing if SQL was generated. No query-result execution time is included in response time.

| Model | Configuration | Correct / N | EX (%) | Mean (s) | Median (s) | Non-LLM (ms) | Warm p95 (s) | Exec errors | Gen errors | CV scan |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| gpt-4o-mini | Direct | 761/1034 | 73.60 | 0.581 | 0.557 | 2.166 | 0.790 | 19 | 0 | -- |
| gpt-4o-mini | Fixed-A | 783/1034 | 75.73 | 0.571 | 0.550 | 2.056 | 0.756 | 38 | 0 | -- |
| gpt-4o-mini | Fixed-B | 770/1034 | 74.47 | 0.603 | 0.561 | 2.199 | 0.808 | 31 | 0 | -- |
| gpt-4o-mini | Fixed-C | 788/1034 | 76.21 | 0.608 | 0.565 | 2.385 | 0.814 | 32 | 0 | -- |
| gpt-4o-mini | Fixed-D | 770/1034 | 74.47 | 0.651 | 0.589 | 2.303 | 0.827 | 23 | 0 | -- |
| gpt-4o-mini | Rules | 789/1034 | 76.31 | 0.674 | 0.580 | 6.297 | 1.441 | 3 | 0 | -- |
| gpt-4o-mini | DAIL-S | 796/1034 | 76.98 | 0.718 | 0.682 | 65.789 | 0.974 | 36 | 0 | -- |
| gpt-4o-mini | DAIL-N | 798/1034 | 77.18 | 0.691 | 0.658 | 70.908 | 0.920 | 37 | 0 | -- |
| gpt-4o-mini | DAIL-CV | 792/1034 | 76.60 | 0.929 | 0.691 | 256.962 | 2.919 | 40 | 0 | table |
| gpt-4o-mini | Full-S | 816/1034 | 78.92 | 0.731 | 0.642 | 70.439 | 1.457 | 8 | 0 | -- |
| gpt-4o-mini | Full-N | 818/1034 | 79.11 | 0.749 | 0.643 | 75.618 | 1.518 | 10 | 0 | -- |
| gpt-4o-mini | Full-CV | 815/1034 | 78.82 | 1.011 | 0.670 | 354.970 | 3.718 | 9 | 0 | table |
| kimi-k2.6 | Direct | 831/1034 | 80.37 | 1.543 | 1.320 | 2.420 | 2.573 | 5 | 0 | -- |
| kimi-k2.6 | Fixed-A | 870/1034 | 84.14 | 1.419 | 1.246 | 2.371 | 2.228 | 5 | 1 | -- |
| kimi-k2.6 | Fixed-B | 856/1034 | 82.79 | 1.593 | 1.373 | 2.463 | 2.582 | 11 | 0 | -- |
| kimi-k2.6 | Fixed-C | 860/1034 | 83.17 | 1.756 | 1.478 | 2.313 | 3.179 | 9 | 0 | -- |
| kimi-k2.6 | Fixed-D | 844/1034 | 81.62 | 1.671 | 1.498 | 2.456 | 2.672 | 9 | 0 | -- |
| kimi-k2.6 | Rules | 832/1034 | 80.46 | 1.792 | 1.374 | 7.900 | 4.200 | 4 | 0 | -- |
| kimi-k2.6 | DAIL-S | 856/1034 | 82.79 | 1.513 | 1.260 | 68.890 | 2.606 | 14 | 0 | -- |
| kimi-k2.6 | DAIL-N | 861/1034 | 83.27 | 1.352 | 1.161 | 70.501 | 2.280 | 10 | 0 | -- |
| kimi-k2.6 | DAIL-CV | 861/1034 | 83.27 | 1.592 | 1.281 | 270.758 | 3.410 | 15 | 0 | table |
| kimi-k2.6 | Full-S | 862/1034 | 83.37 | 1.686 | 1.410 | 86.358 | 3.138 | 0 | 0 | -- |
| kimi-k2.6 | Full-N | 866/1034 | 83.75 | 1.668 | 1.399 | 77.085 | 2.967 | 0 | 0 | -- |
| kimi-k2.6 | Full-CV | 868/1034 | 83.95 | 1.878 | 1.516 | 266.915 | 4.152 | 0 | 0 | table |
| kimi-k3 | Direct | 834/1034 | 80.66 | 4.105 | 3.353 | 2.600 | 8.626 | 1 | 0 | -- |
| kimi-k3 | Fixed-A | 860/1034 | 83.17 | 5.095 | 4.094 | 2.489 | 11.784 | 2 | 0 | -- |
| kimi-k3 | Fixed-B | 854/1034 | 82.59 | 6.523 | 4.713 | 2.552 | 16.637 | 4 | 0 | -- |
| kimi-k3 | Fixed-C | 865/1034 | 83.66 | 5.041 | 3.989 | 2.332 | 10.208 | 2 | 0 | -- |
| kimi-k3 | Fixed-D | 861/1034 | 83.27 | 5.515 | 4.360 | 2.399 | 11.896 | 4 | 0 | -- |
| kimi-k3 | Rules | 844/1034 | 81.62 | 6.413 | 3.869 | 7.296 | 19.815 | 1 | 0 | -- |
| kimi-k3 | DAIL-S | 868/1034 | 83.95 | 4.758 | 3.692 | 83.247 | 10.895 | 3 | 0 | -- |
| kimi-k3 | DAIL-N | 870/1034 | 84.14 | 5.619 | 4.389 | 88.640 | 12.725 | 1 | 0 | -- |
| kimi-k3 | DAIL-CV | 873/1034 | 84.43 | 5.773 | 3.919 | 325.979 | 14.205 | 2 | 0 | exists |
| kimi-k3 | Full-S | 878/1034 | 84.91 | 4.841 | 3.542 | 75.846 | 12.640 | 3 | 0 | -- |
| kimi-k3 | Full-N | 862/1034 | 83.37 | 6.138 | 4.479 | 81.631 | 17.984 | 1 | 0 | -- |
| kimi-k3 | Full-CV | 867/1034 | 83.85 | 6.119 | 4.797 | 267.397 | 14.309 | 0 | 0 | table |

## Fixed-example sensitivity

| Model | Mean EX (%) | SD (pp) | Range (pp) | Gain vs Direct (pp) |
|---|---:|---:|---:|---:|
| gpt-4o-mini | 75.22 | 0.89 | 1.74 | 1.62 |
| kimi-k2.6 | 82.93 | 1.04 | 2.51 | 2.56 |
| kimi-k3 | 83.17 | 0.44 | 1.06 | 2.51 |

## Linking strategy summary (matched model/pipeline pairs)

Descriptive averages across runs, not independent benchmark samples or an equivalence test. CV timings include the recorded scan-strategy mix; use processing-only experiments to compare scan strategies under controlled conditions.

| Linking | Runs | Correct / evaluations | EX (%) | Mean non-LLM (ms) | Scan strategies |
|---|---:|---:|---:|---:|---|
| S | 6 | 5076/6204 | 81.82 | 75.095 | none:6 |
| N | 6 | 5075/6204 | 81.80 | 77.397 | none:6 |
| CV | 6 | 5076/6204 | 81.82 | 290.497 | exists:1;table:5 |

## Paired comparisons

Exact two-sided McNemar tests use matched binary execution outcomes on the same indices. Holm adjustment is reported within each named family and across the 114 available cross-run comparisons in the balanced design. The original two-model and K3-only scopes are also exported separately; their Holm-adjusted values are not interchangeable with the balanced correction. The intervals are unadjusted percentile intervals from 10,000 paired bootstrap replicates (seed 20261207); database-cluster bootstrap resamples whole databases, including all their questions, and uses the resulting question-weighted accuracy difference. The latter is a sensitivity analysis with only 20 clusters. These intervals and tests do not measure repeated-generation variability. Fixed-mean comparisons condition on the four chosen example sets and have bootstrap intervals but no McNemar test. Failure to reject is not equivalence. GPT-versus-Kimi comparisons also differ in provider.

| Comparison (candidate vs baseline) | Gain (pp) | Improved / regressed | McNemar p | Holm all p | DB-cluster 95% CI (pp) |
|---|---:|---:|---:|---:|---:|
| gpt-4o-mini: Rules vs Direct | +2.71 | 33/5 | 4.256e-06 | 0.0003958 | [0.10, 7.06] |
| gpt-4o-mini: Full-S vs DAIL-S | +1.93 | 26/6 | 0.0005351 | 0.04227 | [0.40, 4.01] |
| gpt-4o-mini: Full-N vs DAIL-N | +1.93 | 28/8 | 0.001193 | 0.08711 | [0.30, 4.33] |
| gpt-4o-mini: Full-CV vs DAIL-CV | +2.22 | 34/11 | 0.0008241 | 0.06243 | [0.10, 4.87] |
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
| kimi-k3: Rules vs Direct | +0.97 | 39/29 | 0.275 | 1 | [-1.01, 2.72] |
| kimi-k3: Full-S vs DAIL-S | +0.97 | 38/28 | 0.2678 | 1 | [-1.45, 3.81] |
| kimi-k3: Full-N vs DAIL-N | -0.77 | 26/34 | 0.3663 | 1 | [-2.36, 0.89] |
| kimi-k3: Full-CV vs DAIL-CV | -0.58 | 26/32 | 0.5118 | 1 | [-2.13, 0.67] |
| kimi-k3: DAIL-N vs DAIL-S | +0.19 | 27/25 | 0.8899 | 1 | [-0.84, 1.24] |
| kimi-k3: DAIL-CV vs DAIL-N | +0.29 | 33/30 | 0.8013 | 1 | [-0.61, 1.21] |
| kimi-k3: DAIL-CV vs DAIL-S | +0.48 | 37/32 | 0.6305 | 1 | [-0.83, 1.78] |
| kimi-k3: Full-N vs Full-S | -1.55 | 25/41 | 0.06402 | 1 | [-3.26, 0.00] |
| kimi-k3: Full-CV vs Full-N | +0.48 | 34/29 | 0.6147 | 1 | [-1.13, 1.98] |
| kimi-k3: Full-CV vs Full-S | -1.06 | 29/40 | 0.2284 | 1 | [-3.26, 0.91] |
| Direct: Kimi vs GPT | +6.77 | 115/45 | 2.978e-08 | 2.978e-06 | [1.19, 14.25] |
| Fixed-A: Kimi vs GPT | +8.41 | 114/27 | 6.399e-14 | 7.231e-12 | [5.48, 12.07] |
| Rules: Kimi vs GPT | +4.16 | 89/46 | 0.0002698 | 0.02239 | [1.29, 7.23] |
| DAIL-S: Kimi vs GPT | +5.80 | 100/40 | 4.143e-07 | 4.019e-05 | [2.07, 9.92] |
| DAIL-N: Kimi vs GPT | +6.09 | 98/35 | 4.292e-08 | 4.249e-06 | [2.34, 11.54] |
| DAIL-CV: Kimi vs GPT | +6.67 | 105/36 | 5.08e-09 | 5.181e-07 | [2.61, 11.20] |
| Full-S: Kimi vs GPT | +4.45 | 83/37 | 3.243e-05 | 0.002822 | [1.26, 7.68] |
| Full-N: Kimi vs GPT | +4.64 | 85/37 | 1.649e-05 | 0.001468 | [2.15, 7.35] |
| Full-CV: Kimi vs GPT | +5.13 | 90/37 | 2.872e-06 | 0.00027 | [2.43, 7.84] |
| kimi-k3 Direct vs gpt-4o-mini Direct | +7.06 | 108/35 | 7.381e-10 | 7.824e-08 | [2.88, 12.48] |
| kimi-k3 Fixed-A vs gpt-4o-mini Fixed-A | +7.45 | 111/34 | 9.888e-11 | 1.058e-08 | [2.85, 12.50] |
| kimi-k3 Rules vs gpt-4o-mini Rules | +5.32 | 101/46 | 6.672e-06 | 0.0006005 | [2.03, 8.24] |
| kimi-k3 DAIL-S vs gpt-4o-mini DAIL-S | +6.96 | 106/34 | 8.301e-10 | 8.716e-08 | [3.11, 10.87] |
| kimi-k3 DAIL-N vs gpt-4o-mini DAIL-N | +6.96 | 99/27 | 7.472e-11 | 8.07e-09 | [2.95, 11.75] |
| kimi-k3 DAIL-CV vs gpt-4o-mini DAIL-CV | +7.83 | 114/33 | 1.222e-11 | 1.344e-09 | [3.08, 12.97] |
| kimi-k3 Full-S vs gpt-4o-mini Full-S | +6.00 | 91/29 | 1.219e-08 | 1.231e-06 | [2.31, 10.18] |
| kimi-k3 Full-N vs gpt-4o-mini Full-N | +4.26 | 81/37 | 6.292e-05 | 0.005411 | [0.20, 8.43] |
| kimi-k3 Full-CV vs gpt-4o-mini Full-CV | +5.03 | 90/38 | 4.923e-06 | 0.0004529 | [1.18, 8.77] |
| kimi-k3 Direct vs kimi-k2.6 Direct | +0.29 | 51/48 | 0.8408 | 1 | [-2.27, 2.74] |
| kimi-k3 Fixed-A vs kimi-k2.6 Fixed-A | -0.97 | 44/54 | 0.3634 | 1 | [-3.00, 0.97] |
| kimi-k3 Rules vs kimi-k2.6 Rules | +1.16 | 54/42 | 0.2615 | 1 | [-1.68, 3.50] |
| kimi-k3 DAIL-S vs kimi-k2.6 DAIL-S | +1.16 | 61/49 | 0.2942 | 1 | [-1.00, 3.36] |
| kimi-k3 DAIL-N vs kimi-k2.6 DAIL-N | +0.87 | 51/42 | 0.4069 | 1 | [-0.58, 2.56] |
| kimi-k3 DAIL-CV vs kimi-k2.6 DAIL-CV | +1.16 | 52/40 | 0.2513 | 1 | [-0.58, 2.73] |
| kimi-k3 Full-S vs kimi-k2.6 Full-S | +1.55 | 52/36 | 0.1093 | 1 | [-0.40, 3.40] |
| kimi-k3 Full-N vs kimi-k2.6 Full-N | -0.39 | 48/52 | 0.7644 | 1 | [-2.57, 1.70] |
| kimi-k3 Full-CV vs kimi-k2.6 Full-CV | -0.10 | 41/42 | 1 | 1 | [-2.23, 1.71] |

## Latency and request usage

| Model | Config | EX (%) | Warm mean (s) | Warm median (s) | Warm p95 (s) | Warm p99 (s) | Non-LLM (ms) | LLM attempts/query | Total tokens/query (observed N) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-4o-mini | Direct | 73.60 | 0.581 | 0.557 | 0.790 | 0.914 | 2.166 | 1.000 | NA (0) |
| gpt-4o-mini | Fixed-A | 75.73 | 0.571 | 0.550 | 0.756 | 0.843 | 2.056 | 1.000 | NA (0) |
| gpt-4o-mini | Fixed-B | 74.47 | 0.603 | 0.561 | 0.808 | 1.012 | 2.199 | 1.000 | NA (0) |
| gpt-4o-mini | Fixed-C | 76.21 | 0.608 | 0.565 | 0.814 | 0.979 | 2.385 | 1.000 | NA (0) |
| gpt-4o-mini | Fixed-D | 74.47 | 0.651 | 0.589 | 0.827 | 0.991 | 2.303 | 1.000 | NA (0) |
| gpt-4o-mini | Rules | 76.31 | 0.674 | 0.580 | 1.441 | 2.133 | 6.297 | 1.093 | NA (0) |
| gpt-4o-mini | DAIL-S | 76.98 | 0.718 | 0.682 | 0.974 | 1.198 | 65.789 | 1.000 | NA (0) |
| gpt-4o-mini | DAIL-N | 77.18 | 0.691 | 0.658 | 0.920 | 1.090 | 70.908 | 1.000 | NA (0) |
| gpt-4o-mini | DAIL-CV | 76.60 | 0.929 | 0.691 | 2.919 | 4.628 | 256.962 | 1.000 | NA (0) |
| gpt-4o-mini | Full-S | 78.92 | 0.731 | 0.642 | 1.457 | 2.033 | 70.439 | 1.094 | NA (0) |
| gpt-4o-mini | Full-N | 79.11 | 0.749 | 0.643 | 1.518 | 2.260 | 75.618 | 1.103 | NA (0) |
| gpt-4o-mini | Full-CV | 78.82 | 1.011 | 0.670 | 3.718 | 6.156 | 354.970 | 1.102 | NA (0) |
| kimi-k2.6 | Direct | 80.37 | 1.543 | 1.320 | 2.573 | 4.283 | 2.420 | 1.000 | 166.5 (1034) |
| kimi-k2.6 | Fixed-A | 84.14 | 1.419 | 1.246 | 2.228 | 3.019 | 2.371 | 1.000 | 363.6 (1033) |
| kimi-k2.6 | Fixed-B | 82.79 | 1.593 | 1.373 | 2.582 | 3.995 | 2.463 | 1.000 | 472.9 (1034) |
| kimi-k2.6 | Fixed-C | 83.17 | 1.756 | 1.478 | 3.179 | 7.370 | 2.313 | 1.000 | 339.2 (1034) |
| kimi-k2.6 | Fixed-D | 81.62 | 1.671 | 1.498 | 2.672 | 5.687 | 2.456 | 1.000 | 363.8 (1034) |
| kimi-k2.6 | Rules | 80.46 | 1.792 | 1.374 | 4.200 | 7.976 | 7.900 | 1.066 | 188.8 (1034) |
| kimi-k2.6 | DAIL-S | 82.79 | 1.513 | 1.260 | 2.606 | 4.529 | 68.890 | 1.000 | 317.7 (1034) |
| kimi-k2.6 | DAIL-N | 83.27 | 1.352 | 1.161 | 2.280 | 3.170 | 70.501 | 1.000 | 322.2 (1034) |
| kimi-k2.6 | DAIL-CV | 83.27 | 1.592 | 1.281 | 3.410 | 6.665 | 270.758 | 1.000 | 341.7 (1034) |
| kimi-k2.6 | Full-S | 83.37 | 1.686 | 1.410 | 3.138 | 5.176 | 86.358 | 1.037 | 336.3 (1034) |
| kimi-k2.6 | Full-N | 83.75 | 1.668 | 1.399 | 2.967 | 5.237 | 77.085 | 1.038 | 342.0 (1034) |
| kimi-k2.6 | Full-CV | 83.95 | 1.878 | 1.516 | 4.152 | 6.792 | 266.915 | 1.050 | 369.5 (1034) |
| kimi-k3 | Direct | 80.66 | 4.105 | 3.353 | 8.626 | 14.391 | 2.600 | 1.000 | 340.8 (1034) |
| kimi-k3 | Fixed-A | 83.17 | 5.095 | 4.094 | 11.784 | 20.558 | 2.489 | 1.000 | 568.8 (1034) |
| kimi-k3 | Fixed-B | 82.59 | 6.523 | 4.713 | 16.637 | 38.212 | 2.552 | 1.000 | 686.1 (1034) |
| kimi-k3 | Fixed-C | 83.66 | 5.041 | 3.989 | 10.208 | 26.202 | 2.332 | 1.000 | 539.3 (1034) |
| kimi-k3 | Fixed-D | 83.27 | 5.515 | 4.360 | 11.896 | 28.364 | 2.399 | 1.000 | 584.0 (1034) |
| kimi-k3 | Rules | 81.62 | 6.413 | 3.869 | 19.815 | 43.500 | 7.296 | 1.041 | 367.5 (1034) |
| kimi-k3 | DAIL-S | 83.95 | 4.758 | 3.692 | 10.895 | 24.956 | 83.247 | 1.000 | 518.0 (1034) |
| kimi-k3 | DAIL-N | 84.14 | 5.619 | 4.389 | 12.725 | 24.794 | 88.640 | 1.000 | 517.7 (1034) |
| kimi-k3 | DAIL-CV | 84.43 | 5.773 | 3.919 | 14.205 | 48.097 | 325.979 | 1.000 | 543.1 (1034) |
| kimi-k3 | Full-S | 84.91 | 4.841 | 3.542 | 12.640 | 26.307 | 75.846 | 1.026 | 540.7 (1034) |
| kimi-k3 | Full-N | 83.37 | 6.138 | 4.479 | 17.984 | 30.168 | 81.631 | 1.032 | 549.3 (1034) |
| kimi-k3 | Full-CV | 83.85 | 6.119 | 4.797 | 14.309 | 33.369 | 267.397 | 1.030 | 494.1 (1034) |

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
| kimi-k3 | Rules | all | 1034/1034 | 8 | 2 | 6 |
| kimi-k3 | Rules | correction_requested | 37/37 | 8 | 2 | 6 |
| kimi-k3 | Full-S | all | 1034/1034 | 7 | 0 | 7 |
| kimi-k3 | Full-S | correction_requested | 25/25 | 7 | 0 | 7 |
| kimi-k3 | Full-N | all | 1034/1034 | 7 | 3 | 4 |
| kimi-k3 | Full-N | correction_requested | 28/28 | 7 | 3 | 4 |
| kimi-k3 | Full-CV | all | 1034/1034 | 4 | 2 | 2 |
| kimi-k3 | Full-CV | correction_requested | 25/25 | 4 | 2 | 2 |

Within-run McNemar tests: Holm correction across all available validation runs (12 for the complete design). Separate original two-model and K3-only correction scopes are exported for comparison.

| Model | Configuration | Gain (pp) | McNemar p | Holm p (within scope) |
|---|---|---:|---:|---:|
| gpt-4o-mini | Rules | +2.80 | 2.98e-08 | 3.576e-07 |
| gpt-4o-mini | Full-S | +2.13 | 4.768e-07 | 4.768e-06 |
| gpt-4o-mini | Full-N | +2.22 | 2.384e-07 | 2.623e-06 |
| gpt-4o-mini | Full-CV | +2.03 | 0.0001037 | 0.0009334 |
| kimi-k2.6 | Rules | +0.39 | 0.125 | 0.5469 |
| kimi-k2.6 | Full-S | +0.68 | 0.06543 | 0.3926 |
| kimi-k2.6 | Full-N | +0.29 | 0.4531 | 1 |
| kimi-k2.6 | Full-CV | +1.16 | 0.0004883 | 0.003906 |
| kimi-k3 | Rules | +0.58 | 0.1094 | 0.5469 |
| kimi-k3 | Full-S | +0.68 | 0.01562 | 0.1094 |
| kimi-k3 | Full-N | +0.39 | 0.3438 | 1 |
| kimi-k3 | Full-CV | +0.19 | 0.6875 | 1 |

## Timing and interpretation

LLM attempts are logical generation attempts; HTTP attempts are only instrumented for Kimi. Token means and cache fractions use observed values only; missing values are not zero. Token totals may be incomplete if individual responses omit usage. Latency blocks are chronological and index gaps / time gaps may reflect interrupted runs. Observed latency and Pareto frontiers are descriptive, not causal; provider latency and query difficulty/order can vary. CV search timing is separate from generated-SQL execution. Database-cluster CIs do not establish generalizability to enterprise databases.

## Warnings and review items

- gpt-4o-mini Fixed-B: 579 archived errors; main results retained; latency can span sessions.
- gpt-4o-mini Fixed-C: 1034 archived errors; main results retained; latency can span sessions.
- gpt-4o-mini Fixed-D: 1034 archived errors; main results retained; latency can span sessions.
- kimi-k2.6 Fixed-A: generation error at index 731: Kimi API network: timeout of 180000ms exceeded
- kimi-k2.6 Fixed-C: 1 archived errors; main results retained; latency can span sessions.
- kimi-k3 Fixed-A: 1 archived errors; main results retained; latency can span sessions.
- kimi-k3 Rules: 223 archived errors; main results retained; latency can span sessions.
- kimi-k3 DAIL-S: 1 archived errors; main results retained; latency can span sessions.
- kimi-k3 DAIL-CV: 1 archived errors; main results retained; latency can span sessions.
- kimi-k3 DAIL-CV: EXISTS scanning rather than Table. The prior processing-only experiment established equivalent prompts; latency is not a controlled cross-model scan comparison. Verify matching implementation metadata.
- kimi-k3 Full-S: 2 archived errors; main results retained; latency can span sessions.
- kimi-k3 Full-CV: 1 archived errors; main results retained; latency can span sessions.
- 3 extension build identities across runs (see manifest.csv); confirm that only intended changes occurred (e.g., fixed-set UI or model configuration), with no changes to the evaluated algorithms.
- 2 backend build identities across runs; verify implementation consistency.
- kimi-k2.6: logged kimi_thinking = disabled; compare model latency with inference settings in mind (see manifest.csv).
- kimi-k3: logged kimi_reasoning_effort = low; compare model latency with inference settings in mind (see manifest.csv).

See CSV outputs for detailed counts, profiling, p90/p95/p99, per-database results, request/token coverage, and initial/final SQL.
