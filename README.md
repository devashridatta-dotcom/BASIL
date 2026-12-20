# BASIL PR 354 final testing report

[Download the Excel workbook](reports/BASIL_Phase1_PR354_Test_Report.xlsx).

Final snapshot: 2026-12-20 21:09:34 UTC.
Application commit: `2461dafd902e111f51efcd681e63dd1f65cc18b1`.
[PR #354](https://github.com/elisa-tech/BASIL/pull/354) targets `2.0-dev`.

[Full CI run 50677350886](https://github.com/devashridatta-dotcom/BASIL/actions/runs/50677350886) completed successfully: all 11 jobs passed.
- API: 1,350 passed across 67 files, including four initialization regression cases; 66 warnings.
- Configured frontend unit tests: 16 passed across 2 suites.
- Browser: 123 passed across all 27 files, each executed once; no failures, pending, skipped, missing or unexpected executions.
- Apache: 9 acceptance checks passed.
- Lint, types/build, documentation, deployment checks and the existing-installation upgrade rehearsal passed.

The workbook has 12 sheets covering results, per-file evidence, issue acceptance, the startup fix, measured API coverage, DCO and Phase 2 limits.
API-package coverage is reported as 61% with branch measurement enabled; it is not whole-project or database-package coverage. Apache scenarios overlap the browser suite, and the API suite is also run in shard 0; do not add overlapping counts into a unique grand total.

The previous run 50672925337 failed during concurrent schema initialization before browser shard 2 executed. The application now serializes database creation and schema/seed transactions, fails closed with rollback, and preserves test data on worker startup. Explicit test resets remain supported.

DCO remains action required: both PR commits lack contributor Signed-off-by trailers. No contributor attestation has been added and no PR history has been rewritten.

The integration could push the code to the fork branch, updating the PR, but GitHub returned 403 when editing the upstream PR description. [Replacement PR description](reports/PR354_Description_Update.md) is supplied for manual use.

Phase 2 remains evaluation first: agree Railway WG context, evaluate supported APIs and existing SPDX, identify information gaps, and propose an external read-only SRAC adapter only if the agreed approach cannot address the gaps. Versioned Safety Assertion associations are not yet exported through SPDX.

This is a report-only branch. The validation workflow has read-only repository permissions and checks the workbook with OpenPyXL. No release is published by this branch.
