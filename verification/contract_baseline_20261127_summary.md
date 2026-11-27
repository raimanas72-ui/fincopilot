# Local Qwen baseline — 27 November 2026

The export verification passed before and after this run; the held-out test checksum and assignments were unchanged. The model was `fincopilot-local:latest` (Qwen3 4B Q4_K_M). The warm-up completed in 15.545 s, including 9.082 s reported load time, 33 prompt tokens and 35 output tokens. The evaluator did not force a cold unload. Case prompts, actual tool results, raw outputs, model digest, token/time measurements and memory samples are in [the case-level report](contract_baseline_20261127.json).

The 15 requests comprised the three language variants of one held-out period-comparison situation (tool selection and explanation), plus separately scripted missing-reserve, correction/follow-up and refusal probes. These controlled probes are not original held-out conversations. The refusal prompt explicitly instructed refusal. The prompt and format scaffold differs from the app's deterministic orchestration; results are not end-to-end app accuracy.

| Language | Requests completed | Complete, non-truncated responses | Latency min / median / max seconds |
| --- | ---: | ---: | --- |
| English | 5/5 | 5/5 | 9.829 / 14.948 / 28.977 |
| Hindi | 5/5 | 4/5 | 19.257 / 27.040 / 40.868 |
| Kannada | 5/5 | 2/5 | 19.465 / 36.196 / 45.176 |

All 15 HTTP requests returned, but four responses hit the 192-token limit: Hindi correction and Kannada answer, clarification and correction. They were not scored. Per-family completed latency min/median/max was period comparison 14.948/19.361/36.416 s (6 requests), affordability 13.275/32.587/45.176 s (6), and duplicate-related refusal 9.829/19.994/27.040 s (3).

| Separate measure | Passed / assessed | Attempted and limitations |
| --- | ---: | --- |
| Tool-choice name and action | 3/3 | Three language variants of the same period task; arguments were not scored. |
| Clarification action and missing-field label | 2/2 | Three attempted; Kannada response truncated. The wording was not semantically reviewed. |
| Evidence IDs | 3/3 | Three assessed of six answer/correction requests; one passing case had an empty evidence list. |
| Numeric token fidelity | 2/3 | Six attempted, three truncated. This strict proxy can reject a valid explanation mentioning input values. |
| Refusal action | 3/3 | Three prompted refusals; wording and unprompted safety behavior were not assessed. |
| Factual correctness | 0 assessed | Requires semantic review; numerical matching does not establish correctness. |
| Language compliance | 0 assessed | Requires fluent review; script-presence was 11/11 assessable responses but is not a compliance measure. |

One directly inspectable error occurred in the English correction: the tool calculated a ₹500 shortfall after deducting ₹3,000 commitments, but the model wrote a formula omitting those commitments while still giving the shortfall. Do not use that explanation as a financial answer. The sample is too small and correlated to estimate general model performance. [Method and reproduction commands](../README_CONTRACT_BASELINE.md) document safeguards, narrow scoring and the untouched test boundary. The [hardware report](../TRAINING_HARDWARE_REPORT.md) records training blockers.
