# Plan

## Objective
Deliver a fully reproducible fixed income analysis package in `Codex-FIPS` that answers every exam question in order using the provided datasets as of January 15, 2013.

## Execution Plan
1. Normalize and validate all source datasets.
2. Implement reusable analytics for Nelson-Siegel fitting, pricing, duration, convexity, breakeven inflation, inflation swap valuation, PCA, and hedge backtesting.
3. Draft the report structure section-by-section in the same order as the assignment.
4. Populate the notebook with narrative, equations, tables, figures, and verified calculations.
5. Export or maintain a matching markdown report with the same content.
6. Execute the notebook from a clean state and run reconciliation checks.

## Verification Strategy
- Reprice bonds from fitted curves and inspect residuals.
- Cross-check duration/convexity with finite-difference shocks.
- Cross-check inflation swap implied real rates against nominal minus swap-implied breakeven.
- Validate hedge ratios by scenario shocks and ex-post performance.
- Audit report completeness against the question list.
