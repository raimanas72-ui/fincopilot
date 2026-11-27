# FinCopilot synthetic retail advisor dataset v0.2.0

This package contains **5,544 rows** in English, Hindi and Kannada, derived from **1,848 fictional shop situations** across 12 kinds of questions. There are **48 manually authored scenario stems** and **1,800 generated numeric/ledger configurations**. The generated configurations are distinct inputs and calculations, not 1,800 independent human-authored dialogues. A total of **585 language rows** include an owner follow-up and a second read-only calculation. The others include immediate answers, unanswered clarification, adverse results or missing evidence. No real records or model output were used to create the expected calculations.

The split has **2,808 training**, **1,368 validation** and **1,368 test** rows. All language versions and follow-up turns of each shop situation stay in one split. Each family uses four question stems: two for training, one for validation and one for testing. This holds out some wording within familiar families, but does not measure performance on new financial tasks. Numerical and ledger variations alone are insufficient to teach broad financial advice.

| Family | What it checks |
| --- | --- |
| Customer dues | Sum unpaid invoices; subtract a recorded allocation; distinguish no records from verified zero. |
| Sales versus cash | Separate credit sales, payment of earlier balances and paid purchases. |
| Affordability | Calculate cash after commitments, quoted purchase and owner reserve; ask for a missing reserve. |
| Payment allocation | Show the specified outstanding invoice and preview remaining balance; clarify ambiguity and excess payment. |
| Discount | Calculate discounted price and contribution above unit cost; request missing unit cost. |
| Period comparison | Compare September and October sales; leave percentage undefined when baseline is zero. |
| Expenses | Compare recorded expenses in two periods. |
| Profit | Estimate an operating result only if synthetic stock and cost records are flagged complete. |
| Delayed receipts | Compare on-time and all-delayed receipt scenarios. |
| Supplier bills | Show overdue total and oldest overdue supplier. |
| Cash runway | Divide a cash snapshot by recorded weekly spending; handle zero or missing inputs. |
| Possible duplicates | Flag matching sale fields for review, without deleting entries. |

Run from this directory with a standard Python 3 installation:

```bash
python generate.py
python check.py
python -m unittest -v test_dataset.py
```

Open `data/scenario_index.csv` to browse all 1,848 situations. The `train.jsonl`, `validation.jsonl` and `test.jsonl` files hold one object per language per situation. Each object has an `initial_records` snapshot, any `transactions_and_facts` added after the owner replies, an ordered `tool_trace`, `turns`, the verified `final_answer`, evidence IDs, limitations, group ID, source tag and review status. Treat `initial_records` as the only facts available for the first turn. Source kinds describe synthetic transaction rows, snapshots, planned payments and owner assumptions; they are not a complete chart of accounts or the app's database schema.

Do not feed the complete row into a model prompt: `final_answer`, `tool_results`, future follow-up records and `split` are answer keys or metadata. A training converter should build each dialogue turn incrementally from `initial_records`, adding a later owner's answer and its source record only after the follow-up turn. The held-out `test.jsonl` must stay out of model selection and training.

These are **draft synthetic cases**, not a production training corpus. Similar family logic appears in each split, so success on this test does not establish generalization to a new kind of question. The Hindi/Kannada wording, advice phrasing and accounting assumptions are unreviewed drafts. An independent reviewer should correct them before training a deployed model. A stronger corpus needs many more human-authored scenarios, realistic multi-entry ledgers, true missing-data dialogue, varied periods and a separate evaluation set of unfamiliar families. Neither code execution nor row count demonstrates that a model has learned them.

The generator is deterministic and uses Python `Decimal`. The checker verifies SHA-256 digests, split boundaries, evidence references and regenerated calculations. Nothing in this package reads FinCopilot accounts, sends information to a service, writes transactions or runs fine-tuning. No third-party examples were included; the owner should choose redistribution terms before publishing the dataset.
