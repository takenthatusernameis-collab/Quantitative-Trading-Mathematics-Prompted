# NEXT_TASK.md — Cycle 1303 (2026-12-31) — H189 formally closed as data-blocked on the broad universe (Assets denominator)

> **Resolution.** Per the Cycle 1302 blocker (first-hand verified): SEC XBRL `frames` does not serve the `us-gaap/Assets` (instant/balance-sheet) tag for any duration or instant period (HTTP 404 across CY2016–CY2025 and all instant-date probes). `gross_profitability = (Revenues − CostOfRevenue)/Assets` therefore cannot be built from the bounded frames path. The per-CIK `companyfacts` crawl is unbounded and is not a bounded alternative within the session bar. Revenue×cost clears the bar (496 simultaneous) but the Assets denominator does not. Per the register ("do not fabricate a verdict before the run") and reliability rules, H189 is formally closed as **data-blocked on the broad universe** without a verdict. No runner/backtest/verdict fabricated; gates unchanged.

> **What remains.** High-water stays H201. No H-ID fabricated. H202 still requires maintainer-authorized paid/consensus data. The revenue×cost coverage (496) is recorded as a durable finding; a future H-ID could revisit gross profitability only if a bounded PIT `Assets` source is authorized.

> **Do NOT Repeat.** Do not re-probe revenue×cost (already 496). Do not re-run the full suite unchanged. Do not edit `.github/workflows/**` or `tests/test_gates_workflow.py`. No commit/push by the agent. No H202 fabrication.

**Tests:** focused 15 passed / 0 failed (coverage guard + probe). `verify_hypothesis_inventory.py` → IN SYNC H201. ruff clean.