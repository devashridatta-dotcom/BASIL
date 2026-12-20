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
