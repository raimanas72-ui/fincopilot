# Retail dataset to advisor tool mapping

The original v0.2.1 dataset and its answer keys are unchanged. The initial audit classified 462 rows in each of five families as missing (2,310 rows), and 462 rows in each of seven families as partial (3,234 rows). The missing entries reflected absent allowlisted calculations. Partial entries combined metric-name differences with substantive gaps in evidence, allocation, completeness or time-period semantics; a matching number alone did not resolve those gaps.

The previous missing families were **allocation, profit, supplier dues, cash runway and duplicates**: the advisor registry had no matching calculation for each, accounting for 5 × 462 rows. The earlier partial families were:

| Earlier dataset family | Earlier advisor tool | Why it was partial |
| --- | --- | --- |
| Dues | `customer_dues` | FIFO allocation by customer differed from explicit invoice allocation, and an empty ledger could not verify zero. |
| Sales versus cash | `period_summary` | Metric names differed, and earlier-balance receipts could not be established from payment rows alone. |
| Affordability | `affordability` | The arithmetic existed under a different result schema; cash, reserve and commitments were assumptions rather than verified snapshots. |
| Discount | `unit_margin` | Metric names differed and the dataset's unit-cost record had no equivalent verified ledger field. |
| Period comparison | `compare_periods` | Absolute changes existed, but the dataset also required percentage change and an undefined zero baseline. |
| Expenses | `compare_periods` | The generic result schema differed and did not include the requested expense percentage. |
| Delayed receipts | `delayed_payment` | Input and output names differed; cash and projected receipts were owner-supplied scenario assumptions. |

All twelve dataset names are now registered through the account-scoped `advisor_tools.run` allowlist. New results have `tool`, `action`, `metrics`, `period`, `assumptions`, `limitations` and `source_transaction_ids`. Source IDs are capped at 250 and include a total count and truncation flag; open-sale lists likewise report when capped. `period` is null for input-only scenarios without a supplied period; user-entered values are labelled as assumptions, not fabricated ledger records. An account must be authenticated even for input-only scenarios. No tool saves a transaction.

| Dataset family/tool | Current advisor tool | Result metrics | Current mapping | Reason and remaining distinction |
| --- | --- | --- | --- | --- |
| `dues` / `read_only_dues` | `read_only_dues` | `outstanding_total_inr` | Partial | The ledger does not persist receipt-to-sale allocations. Explicit scoped allocations are required; no records means unknown unless the owner confirms completeness. The dataset returns recorded zero with a limitation. |
| `sales_vs_cash` / `read_only_sales_vs_cash` | Same | `sales_inr`, `prior_receipts_inr`, `cash_movement_inr` | Partial | Prior-balance receipt IDs are owner-supplied because the ledger does not link receipts to earlier sales. Sales and cash movement are distinct. |
| `allocation` / `read_only_allocation` | Same | `selected_invoice`, `outstanding_before_inr`, `outstanding_after_inr`, or `excess_inr` | Partial | Existing sales have transaction IDs, not invoice numbers or stored allocation links. Proposed amounts are previewed only; confirmation is required in the existing transaction flow. |
| `affordability` / `read_only_affordability` | Same | `headroom_after_purchase_and_reserve_inr` | Partial | Cash, commitments, reserve and purchase quote are supplied assumptions, not verified ledger snapshots. |
| `discount` / `read_only_discount` | Same | `discounted_price_inr`, `contribution_before_other_costs_inr` | Partial | Unit cost, list price and rate are supplied assumptions; the existing ledger does not store unit cost. |
| `period_compare` / `read_only_period_compare` | Same | `prior_period_inr`, `current_period_inr`, `change_inr`, `percentage_change` | Full for the dataset schema | Account-scoped recorded sales; a zero baseline produces an undefined percentage. |
| `expenses` / `read_only_expenses` | Same | `prior_period_inr`, `current_period_inr`, `change_inr`, `percentage_change` | Full for the dataset schema | Compares recorded paid expenses; a zero baseline produces an undefined percentage. |
| `profit` / `read_only_profit` | Same | `estimated_operating_result_inr` | Partial | Stock completeness and COGS are owner-supplied inputs; no inventory or COGS verification is stored in the ledger. It is not taxable or definitive profit. |
| `late_receipts` / `read_only_late_receipts` | Same | `on_time_period_end_inr`, `delayed_period_end_inr` | Partial | Owner-supplied cash, projected receipts and obligations; a scenario, not a forecast. |
| `supplier_due` / `read_only_supplier_due` | Same | `overdue_total_inr`, `oldest_overdue_supplier` | Partial | The ledger has no supplier due dates or payment allocations. Due dates must be supplied and recorded supplier payments require review. |
| `cash_runway` / `read_only_cash_runway` | Same | `runway_weeks_at_historic_outflow` | Partial | Cash and historic weekly outflow are supplied inputs; a zero outflow gives an unknown ratio. This is not a forecast. |
| `duplicates` / `read_only_duplicates` | Same | `possible_duplicate` (and `pairs` for a broad scan) | Full for the dataset schema | Date, party and amount are compared; a match is a review flag, not grounds for automatic deletion. |

The current family-level classification is **1,386 full, 4,158 partial and 0 missing rows**. The partial status is intentional: making missing fields appear verified, assigning receipts to invoices without evidence, or converting an unknown balance to zero would be misleading. Counts reflect dataset language rows, not independent situations. See `verification/retail_dataset_audit_v0.2.1.json` for the actual fixture comparisons and remaining differences.
