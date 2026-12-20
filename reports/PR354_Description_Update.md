## Phase 1
Implements native traceability roots (#342; #343–#352) and versioned Safety Assertions (#353): root/snippet APIs and UI, revisions, independent multi-root views and coverage, root-specific repair, copying, HTML/SPDX root context, immutable assertion associations, migration, deployment fixes and documentation. Includes protection against stale HTTP responses restoring removed roots or replacing current views.

Legacy compatibility readers/writers are removed before the final transactional column-removal step. Existing installations must back up data, stop old workers and follow docs/source/native_roots.rst. Official v2.0.0 tagging remains a maintainer release step.

## Database startup follow-up
Serializes database creation and schema/seed initialization across API workers. Worker startup preserves existing test data; explicit test resets remain supported. Failed initialization rolls back and propagates the error. Four PostgreSQL regression cases cover concurrent fresh startup, existing test-data preservation, rollback/retry and explicit reset.

## Final validation of the updated PR head
[Full workflow](https://github.com/devashridatta-dotcom/BASIL/actions/runs/50677350886) for commit 2461dafd902e111f51efcd681e63dd1f65cc18b1:
- All 11 jobs passed.
- API: 1,350 passed across 67 files; 66 warnings.
- Configured frontend unit suite: 16 passed, 2 suites.
- Browser: 123 passed across all 27 files, each executed once; no failures, pending, skipped, missing or unexpected executions.
- Apache: 9 acceptance checks passed.
- Type checking, production build, lint, documentation, deployment checks and existing-installation upgrade rehearsal passed.
API-package coverage was reported as 61% with branch measurement enabled; this is not whole-project or database-package coverage.

- Four new API regression cases cover concurrent fresh database creation, concurrent startup preserving existing test data, rollback/retry after failure and explicit test reset.

The previous PR-head run 50672925337 failed before browser shard 2 executed because multiple workers raced during schema initialization. The updated run validates the fix on the actual PR head.
DCO remains action required: both commits require valid contributor Signed-off-by trailers. Functional tests and contributor sign-off are separate gates.

## Previous full validation
[All 11 CI jobs passed](https://github.com/devashridatta-dotcom/BASIL/actions/runs/50660047619):
- API: 1,346 passed; 66 warnings.
- Configured frontend unit suite: 16 passed, 2 suites.
- Browser: 123 passed across all 27 files, each executed once; zero failures, pending, skipped, missing or unexpected executions.
- Apache: 9 acceptance checks passed.
- Type checking, production build, Python/JavaScript lint, documentation and deployment shell/checkout checks passed.
- Existing-installation rehearsal passed: original-source seed, migration applied twice, then native ORM, IDs/revisions, roots, coverage, HTML and SPDX verified.

Jest selects .test.ts files; the existing .test.tsx suite is outside that configuration. Upgrade testing used a disposable database.

The original review commit 0a7abf4 had the identical Git tree (2152ccaa7dddec3d165959994080b39a6d8938af) of validated commit b1455ec3da9fa66a661511260f51248658425d69. Those linked results validate the original source tree; the database startup follow-up is validated by the separate rerun above.

## Phase 2
1. Agree the Railway WG use case and required safety context.
2. Evaluate supported APIs and existing SPDX export. Root/snippet context is implemented; versioned Safety Assertion associations are not yet exported by SPDX.
3. Identify gaps in determination provenance, evidence references and revision-specific context.
4. Propose an external read-only SRAC adapter/exporter only if the agreed API/SPDX approach cannot resolve those gaps.

Any adapter preserves existing determinations and provenance; authorized engineers retain safety decisions. A complete native SRAC model and external exporter are outside Phase 1. The railway acceptance example is illustrative, not WG sign-off or a safety assessment.

@pellecchialuigi : Thank you. I would recommend you do additional rounf of testing