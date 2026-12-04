# P01-C01 through P01-C03 — Correction Evidence

## Test environment

- Tested worktree HEAD: `581a71ad959ab257f8f38182708f7a60043fff4b`
- Test command: `PYTHONPATH=src/Sourcing.Web ./my_venv/bin/pytest -q`
- Final result: **30 passed, 1 warning**
- Warning: existing Starlette/FastAPI TestClient notice recommending `httpx2`
- PostgreSQL database: actual application database used by integration tests
- No commit was created.

## P01-C01 — Organization visibility

**Implementation**
- `GET /api/v1/organizations` now derives discoverable organization IDs from active memberships for the authenticated `sub`.
- Inactive organizations and organizations without a membership are excluded.

**Regression evidence**
- HTTP test: `test_organization_list_is_limited_to_authenticated_memberships`
- Result: **PASS**
- The test proves a member sees its organization and cannot see a separate organization.

## P01-C02 — Transactional audit and history

**Implementation**
- Shared `record_mutation()` helper creates `AuditLog` and `RecordVersion` rows before the existing mutation commit.
- Applied to organization, buying-unit, site, category, item/service, supplier and supplier-scope mutations implemented in P01.
- Category updates increment the entity version and snapshot the updated state.

**Regression evidence**
- HTTP test: `test_category_mutation_creates_audit_and_history_in_same_commit`
- Unit test: `test_version_and_audit_are_committed_together`
- PostgreSQL rollback test: `test_postgresql_audit_and_version_commit_rolls_back_atomically`
- Final result: **PASS**

## P01-C03 — Authorized history retrieval and denial

**Implementation**
- History retrieval requires `audit.read`.
- PostgreSQL-compatible correlated existence query prevents duplicate versions and applies organization/entity filters.
- Unauthorized `read_only_user` access is denied.

**Regression evidence**
- HTTP test: `test_history_authorized_and_unauthorized_access`
- Authorized auditor receives version 1 with the original category snapshot.
- Unauthorized read-only user receives HTTP 403.
- Result: **PASS**

## Overall disposition

P01-C01: **PASS**
P01-C02: **PASS**
P01-C03: **PASS**

These outcomes validate only P01. Procurement bidding, award, contract and performance functionality remain future-phase functionality.
