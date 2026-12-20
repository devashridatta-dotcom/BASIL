# Phase 1 implementation review

This branch is an incremental implementation of [traceability roots (#342)](https://github.com/elisa-tech/BASIL/issues/342) and [versioned Safety Assertions (#353)](https://github.com/elisa-tech/BASIL/issues/353). It retains the legacy component/document workflow for compatibility. Passing regression tests does not mean that every draft sub-issue of #342 is implemented.

## Implemented and covered by regression tests

- Root creation, listing, revision selection, ordering and removal guards.
- Resolution of pinned work-item content from its history table.
- Persistent document snippets, revisions, stale-text detection and mapping deletion guards.
- Root-specific mappings and section boundaries.
- Copying roots, snippets and mapping root IDs when creating a component version.
- PostgreSQL upgrade scripts, repeat execution, preservation of existing custom roots, and legacy mapping/history backfill.
- Root foreign keys on current mappings and history, including repair when a root_id column already exists without its foreign key.
- Cascading removal of roots, snippets and snippet history when a component is deleted.
- Safety Assertion creation, revision history, reuse, usage lookup and deletion guards.
- Immutable version references in assertion associations; usage displays the referenced assertion revision rather than substituting the latest classification or rationale.
- Association removal without editing the referenced assertion or work-item revision.
- Usage lookup for component-level assertions and nested mapping descendants.
- Validation of assertion classification/rationale and duplicate root revision changes.
- Railway browser coverage for a document root, an independent snippet, assertion creation, association, revision history and association removal.

## Remaining #342 acceptance work

The following are implementation gaps, not claims of existing capabilities:

| Draft issue | Status in this branch |
| --- | --- |
| #343: full-stack mapping_api to mapping_root rename | Not implemented; legacy model names, tables and routes remain. |
| #344: roots and snippet data model | Implemented with regression coverage; root FK consistency and history cleanup were corrected during review. |
| #345: roots/snippets APIs and revision listing | Core operations implemented. Existing-item search and a complete validation/permission matrix still need acceptance review. |
| #346: multi-root engine and related workflows | Root section engine and component-version copying implemented. Dynamic view, per-root specification repair, HTML and SPDX export still use legacy paths and require completion. |
| #347: Manage Roots UI | Basic management and revision input implemented. Search, uploaded-file selection and the proposed revision dropdown remain to be completed. |
| #348: per-root snippets and dynamic view | Standalone snippets and mapping-root selection implemented. Multi-root dynamic view acceptance remains outstanding. |
| #349: reject legacy reference-document writes | Not implemented; legacy API inputs remain accepted. |
| #350: remove Dashboard reference-document field | Not implemented; legacy component creation remains available. |
| #351: final 2.0 migration and column removal | Incremental migration scripts implemented and tested. The consolidated rename/drop-column migration and model removal are not implemented. |
| #352: release and deployment polish | Final 2.0 documentation, release version and release tag remain outstanding. |

Do not treat legacy SPDX or HTML export as validated exchange of the new multi-root/assertion context. Do not remove the legacy columns while this compatibility implementation still reads them.

## Follow-up review of Gaps 2–9

| Gap | Verified status | Evidence and remaining work |
| --- | --- | --- |
| 2 / #345: API completeness | Partial | Existing `/sw-requirements?search=` and `/documents?search=` endpoints already provide reusable item search through `filter_query`. Root selection can consume their IDs. The Manage Roots picker is not wired to them. Root/snippet CRUD authorization now has a public/private component matrix for anonymous users, readers and guest accounts. A complete input-validation and concurrency matrix remains outstanding. |
| 3 / #346: dynamic traceability, repair and exports | Partial | `ApiDynamicViewMapping` still loads `api.raw_specification_url`; it does not use the root section engine. Legacy specification checking/repair now enforces read/write permissions and rejects nonlegacy root configurations with 409, preventing operations against the wrong document. The single-document additive-backfill case remains compatible. This guard does not implement root-specific repair. HTML and SPDX still require root-aware implementation and multi-root validation. |
| 4 / #347: Manage Roots UI | Partial | `ManageRootsModal` has a manual existing-item ID field, a document URL/path text box, free-text revision input and a revision-list button. It has no existing-item/root search widget, uploaded-file picker or revision dropdown. The basic railway scenario passes; full UI acceptance across root types, uploads and permissions remains outstanding. |
| 5 / #348: snippets throughout dynamic view | Partial | A regression test now verifies independent boundaries for two roots containing identical text and that making one source stale does not change the other. The legacy dynamic view still prevents claiming this works throughout that view. |
| 6 / #349: stop legacy writes | Not implemented | `ApiModel` still exposes `raw_specification_url`; component POST/PUT still use the legacy field contract. Rejecting this input must be coordinated with the Dashboard and compatibility consumers. |
| 7 / #350: Dashboard field removal | Not implemented | `APIForm` and `APIListingPageSection` retain the reference-document state and inputs. An existing `UserFileSelect` component can be reused for the root picker, but it is not integrated there yet. |
| 8 / #351: final migration | Partial | Additive scripts, backfill, idempotence and an isolated legacy-shaped PostgreSQL schema are tested. There is no consolidated `postgres_2_0_0.sql`, legacy column/class removal or full upgrade rehearsal using a copy of an existing installation. Keep the legacy columns until their readers and writers have been removed. |
| 9 / #352: release readiness | Partial | This review and migration cautions exist. Final user/deployment documentation, the 2.0 changelog/version and release tag are not complete. No 2.0 release is created by this work. |

Source checkpoints: [API resources and search](../api/api.py), [Manage Roots](../app/src/app/Mapping/Modal/ManageRootsModal.tsx), [Dashboard form](../app/src/app/Dashboard/Form/APIForm.tsx), [component HTML](../db/models/api.py), [SPDX export](../api/spdx_manager.py), and [migrations](../db/models/migration).

### Safety Assertion acceptance matrix (#353)

The assertion tables, versioning mechanism and association schema are retained. The expanded PostgreSQL API suite passes 1,265 tests, including the cases below. The follow-up adds acceptance coverage to [test_safety_assertion.py](../api/test/test_safety_assertion.py).

| Scenario | Acceptance coverage |
| --- | --- |
| One assertion used by multiple work items | `test_same_assertion_can_be_reused_across_work_item_types`; covers a requirement and a document, usage lookup, and deletion still being blocked after only one use is removed. |
| Different assertion revisions used by different work-item revisions | `test_assertion_and_work_item_revisions_keep_independent_immutable_associations`; verifies the (assertion v1, item v1) and (assertion v2, item v2) pairs and their distinct historical classification/rationale. |
| Assertion changes after association | `test_revision_links_remain_pinned_and_can_be_removed` and the revision matrix; the earlier link retains its original assertion content. |
| Work item changes after association | The revision matrix verifies that creating item v2 does not move or duplicate the existing v1 association. Work-item history snapshots remain distinct. |
| Deletion while associations exist | The pinned-link and reuse cases verify conflict responses until associations are removed. |
| Unauthorized modifications | `test_assertion_mutations_require_authentication_and_write_role` covers assertion and association writes, unauthenticated reads, and unchanged data after rejected operations. Component/root/snippet authorization is separately covered in `test_phase1_authorization.py`. |
| Component version copied with assertions | `test_component_copy_preserves_work_item_assertions_without_reasserting_component`, for both fork and new-version routes. Unchanged shared work-item revisions retain their existing links; component-level assertions remain attached to the original component revision. No fresh determination or assertion revision is created for the copy. |

The copy behavior preserves references and provenance. It does not automatically reassess or approve a new component. Authorization tests use the existing account-role and component-permission policy; authority-based approval governance is outside #353.

### Additional defects found during the gap review

- The legacy repair endpoint could change offsets without checking component write permission. It now rejects unauthorized callers, and the Dashboard supplies the logged-in credentials.
- Legacy checking/repair could analyze all mappings against the single old reference document even after roots were configured. These operations now return a clear conflict response for nonlegacy root configurations until a root-scoped implementation is available. A single latest document root created by the additive backfill retains the original workflow.
- Repair now records the authorized editor while preserving the original creator.
- Component fork now checks source read permission, and new-version creation requires an authenticated writer account. Acceptance tests cover anonymous users, guest accounts and readers denied access to the source.

These corrections do not complete the multi-root dynamic view, root-specific repair, root-aware exports or final migration.

## Validation

The workflow runs:

1. Python flake8 and the repository's Prettier check.
2. The complete PostgreSQL-backed API pytest suite, including migration tests.
3. Frontend TypeScript checking, the configured Jest suite and a production build.
4. Four isolated Podman demo deployments partitioning all Cypress specification files, including phase1_railway.cy.js. Each specification is assigned once by its sorted index; each environment has its own database. The Cypress module-API runner checks that every assigned file executed and writes a browser execution summary artifact.
5. The Apache deployment and its login smoke test.

The configured Jest suite currently selects .test.ts files; the legacy App .test.tsx suite is not included by that existing configuration. The Apache login smoke test alone is not full browser validation. Use the individual job conclusions and test summaries for the exact branch commit under review.

Migration scripts:

- db/models/migration/postgres_traceability_roots.sql
- db/models/migration/postgres_safety_assertions.sql

Back up an existing database and validate the scripts on a copy before upgrading a maintained instance. Stop API workers before applying the migration so open application transactions cannot retain locks on tables being altered. SQL migrations must run before deploying ORM code that queries the new tables/columns. SQLAlchemy create_all initializes fresh databases but does not upgrade existing tables.

## Interoperability boundary

Safety Assertions are native BASIL records. This work does not implement the complete SRAC exchange model or an external SRAC adapter. After the native capabilities pass railway acceptance, evaluate supported APIs and SPDX export against the required revision, provenance and evidence context. Propose an external adapter only for gaps that remain after that evaluation. An adapter must preserve existing determinations and must not make safety-relevance decisions.
