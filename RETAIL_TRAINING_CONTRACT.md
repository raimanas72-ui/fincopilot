# Advisor tool contract and synthetic export audit

This describes the code inspected for export v1.0.0, not a claim that a model has been trained or can call tools. `services.advisor_tools.run(name, arguments)` accepts an allowlisted name and a JSON object; it rejects a model-supplied `business_id`. Ledger queries are scoped to the authenticated business. Amounts are decimal INR strings; periods and dates are ISO strings. IDs are account-scoped transaction integers. Missing inputs are not generally verified zero. These tools are implemented, but reachability through individual conversational routes varies. `advisor.respond` orchestrates its own calls; it does not execute a general model-generated tool-call protocol.

In the table, `E` means evidence `{transaction_ids, transaction_count, truncated}`. Retail tools return `{tool, action, metrics, period, assumptions, limitations, source_transaction_ids, source_transaction_count, source_transaction_ids_truncated}`; clarification may additionally return `missing_field` and other fields described below. `period` may be null. Details omitted from a row are optional, defaulting to null unless shown. Runtime errors reject invalid inputs and IDs.

| Allowlisted name and arguments | Output and financial meaning / scope |
| --- | --- |
| `period_summary(start,end)` | `{tool,period,facts_rupees,evidence:E,assumptions,limitations}`; account ledger sales, purchases, expenses, receipts and cash movement, not opening cash or profit. |
| `compare_periods(start,end,comparison_start,comparison_end)` | `{tool,current,comparison,changes_rupees,assumptions,limitations}`; two scoped period summaries and absolute changes. |
| `customer_dues(as_of,sort_by='outstanding')` | `{tool,as_of,total_rupees,overdue_rupees,customers,customer_count,customers_truncated,assumptions,limitations}`; assumes oldest-first customer payments and 30-day overdue; customer entries include capped sale/payment evidence IDs. Not invoice allocation. |
| `affordability(cash,commitments,reserve,purchase)` | `{tool,missing,inputs_rupees?,facts_rupees,assumptions,limitations}`; user-supplied scenario, returns available and post-purchase balances. |
| `unit_margin(price,cost,discount_percent)` | `{tool,missing,inputs?,facts_rupees?,assumptions?,limitations}`; supplied price, cost and discount, with discounted price and unit margin. |
| `delayed_payment(opening_cash,inflows,outflows,delayed_receipts)` | `{tool,missing,inputs_rupees?,facts_rupees?,assumptions?,limitations}`; supplied timing scenario, not forecast. |
| `completeness()` | `{tool,facts,evidence:E,assumptions,limitations}`; scoped record count, opening cash and inventory known flags; cannot prove completeness. |
| `read_only_dues(allocations,records_complete=false,as_of,invoice_limit=250)` | Retail wrapper; `outstanding_total_inr` (possibly null), open invoices/count/truncation; unallocated payment IDs and clarification when needed. `allocations` is a list of `{sale_id,payment_id,amount}` owned by the current account; explicit owner-supplied allocation, no inferred zero. |
| `read_only_sales_vs_cash(start,end,prior_receipt_ids)` | `sales_inr`, `prior_receipts_inr`, `cash_movement_inr`; prior-receipt IDs are owner classifications, and missing attribution may clarify. |
| `read_only_allocation(customer,payment_amount,selected_invoice_id,allocations,as_of)` | Preview and open invoice list/count/truncation; selected transaction ID, before/after amounts or excess; asks for customer, invoice, amount or prior allocations. No payment is saved. |
| `read_only_affordability(cash,commitments,reserve,purchase)` | Scenario `headroom_after_purchase_and_reserve_inr`, or missing-field clarification; assumptions are supplied, not verified cash. |
| `read_only_discount(price,cost,discount_percent)` | `discounted_price_inr`, `contribution_before_other_costs_inr` or clarification; supplied cost is not ledger COGS. |
| `read_only_period_compare(start,end,comparison_start,comparison_end,kind='sale')` | `prior_period_inr`, `current_period_inr`, `change_inr`, `percentage_change`; kind is `sale` or `expense`, zero denominator is null. |
| `read_only_expenses(start,end,comparison_start,comparison_end)` | Same metrics for paid recorded expenses; does not establish why categories changed. |
| `read_only_profit(start,end,cost_of_goods_sold,records_complete)` | `estimated_operating_result_inr` only with owner-supplied COGS and completeness, otherwise clarification; purchases are not COGS. |
| `read_only_late_receipts(opening_cash,expected_receipts,upcoming_payments)` | `on_time_period_end_inr`, `delayed_period_end_inr`; supplied scenarios, not a forecast. |
| `read_only_supplier_due(as_of,due_dates)` | `overdue_total_inr`, `oldest_overdue_supplier` or clarification; due dates map transaction IDs to owner-supplied dates; supplier allocations are unavailable. |
| `read_only_cash_runway(cash,weekly_outflow)` | `runway_weeks_at_historic_outflow`, null for zero outflow; supplied assumptions and no forecast. |
| `read_only_duplicates(transaction_ids)` | `possible_duplicate` and sometimes `pairs`; exact date, party and amount flag only. Two explicit IDs must belong to the account; never automatically deletes. |

## Response format and limits

Current model calls elsewhere in the app use task-specific JSON classification/extraction; there is no existing generic response envelope for model-driven tool dispatch. For this export only, the proposed supervised protocol is `{ "type":"tool_request", "name":<allowlisted name>, "arguments":<object> }`, `{ "type":"clarification", "question":<text>, "missing_field":<field> }`, or `{ "type":"final", "text":<text>, "source_transaction_ids":[<integers>], "limitations":[<strings>] }`. A future adapter and validation are required before this protocol could be used in the app. The current export contains no clarification or follow-up examples; its final answers and translations are unreviewed drafts. Each JSONL item is one step: feed only `prompt` and `completion`, never the full row or fixture metadata. Tool output is present only in a final-step prompt after the assistant tool request; first-step prompts contain initial records only. Separate fictional fixtures support verification and are not customer data.

## Recomputed classification

The earlier 3,234 partial and 2,310 missing figures used the old seven-family mapping: five families lacked an equivalent. Current code has all 12 retail names; the prior broader v0.2.1 audit found 1,386 full and 4,158 partial, zero missing. That earlier classification assessed family-level calculation coverage using synthetic projections, not whether every record, source claim and answer can be faithfully exported. Here all original call arguments use `record_ids`, which the actual functions do not accept: **0 rows are directly usable**, 927 are deterministically mapped and verified, and 4,617 are quarantined for this export. The nine partial families are quarantined conservatively because their record provenance, invoice links or verified inputs cannot be represented faithfully. Their calculations are implemented; this is not a claim they are missing. It may be possible to recover particular rows with additional explicitly attributed owner inputs and reviewed answers, but no such facts are invented here.

| Family | Mapped | Quarantined | Main issue |
| --- | ---: | ---: | --- |
| dues | 0 | 462 | Allocation/completeness not stored; empty is not verified zero. |
| sales_vs_cash | 0 | 462 | Earlier-balance receipt classification is owner supplied. |
| affordability | 0 | 462 | Verified snapshot and commitments are not stored. |
| allocation | 0 | 462 | External invoice labels and allocations are not stored. |
| discount | 0 | 462 | Stock unit-cost records unavailable. |
| period_compare | 348 | 114 | Zero-value sale is invalid as an app ledger record. |
| expenses | 231 | 231 | Cause or rent detail is unsupported by aggregate records. |
| profit | 0 | 462 | COGS and stock completeness are not ledger facts. |
| late_receipts | 0 | 462 | Verified snapshots and expected receipts are not ledger facts. |
| supplier_due | 0 | 462 | Due dates/allocations are not stored. |
| cash_runway | 0 | 462 | Verified snapshot and historic outflow are not ledger facts. |
| duplicates | 348 | 114 | “Yesterday” conflicts with scenario and record dates. |

For period fixtures only, the app requires an exact day whereas the source has a month. The checker privately runs both the first and last day of that month and retains a row only if the actual tool output is identical. Neither invented day is put into model-visible records or tool outputs. IDs are mapped to isolated synthetic integers, with a reversible map and transformation reasons recorded. These checks do not verify fluency, the full semantic quality of answers, or independent accounting review.

The original has 48 authored stems and 1,800 generated situations, not 1,848 independent authored questions. There are 1,848 rows per language; the export retains 309 per language. Original train/validation/test counts are 2,808/1,368/1,368; export case counts are 585/114/228, respectively, each with two supervised steps. All 585 original multi-turn rows are quarantined, so this export cannot teach follow-up or clarification. Group/split assignments remain unchanged; exact and number-normalized source questions show zero cross-split matches under the checker's normalization. This check does not detect semantic paraphrases. The held-out split is excluded from training and model selection; the shared underlying authored templates still limit generalization claims.

Next: independent accountants and fluent Hindi/Kannada reviewers must examine retained responses and limitations. Add independently authored realistic scenarios, clarify source provenance, and create a locked unfamiliar-task test set with new writers and families. The export supports supervised examples for sales/expense comparisons and duplicate review only; it does not support training the other nine families or broad advisor capability.
