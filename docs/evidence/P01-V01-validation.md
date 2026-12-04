
# P01/V01 — Validation and Acceptance Evidence

## P01 completion verification

- Protected routes use verified JWT bearer identity.
- Protected API authorization uses active database memberships.
- Organization, buying-unit, and site scope enforcement is implemented.
- All six approved SS-OQ-01 roles are retained.
- Membership creation and revocation are server-authorized.
- Supplier documents are stored outside public static content.
- Document upload/download enforce authentication and supplier scope.
- Document validation includes file-size, filename, extension, and MIME checks.
- Audit events are recorded for successful and denied document operations.
- Record changes create audit records and historical snapshots transactionally.
- A PostgreSQL rollback probe is included for audit/version transaction integrity.

## Automated validation

- Full test suite: 27 passed in 1.73s.
- HTTP integration tests: 3 passed in 1.29s.
- Command:
  `PYTHONPATH=src/Sourcing.Web ./my_venv/bin/pytest -q`
- HTTP integration command:
  `PYTHONPATH=src/Sourcing.Web ./my_venv/bin/pytest tests/test_http_p01_integration.py -q`
- PostgreSQL schema readback: nine P01 tables confirmed.
- Alembic current/head: `51f70b166a8d (head)`.
- One existing Starlette deprecation warning concerning httpx.

## HTTP integration coverage

Verified through the actual FastAPI application:

- Authorized supplier document upload.
- Authorized document download and file-content verification.
- Successful upload/download audit event verification.
- Unauthorized-role document download denial.
- Denied document access audit event verification.
- Cross-organization supplier listing denial.
- Cross-organization scope manipulation denial.
- Cross-organization document access denial.
- JWT identity and real database memberships used in HTTP tests.

Result: PASS.

## Organization isolation

- Independent ORG-A and ORG-B data was used in isolation testing.
- Reusing external item code LAP-001 across organizations was supported.
- Organization-specific item listing returned only the corresponding organization's record.

Result: PASS.

## Role permissions and scoped access

- Centralized permission matrix covers all six approved roles.
- Organization, buying-unit, and site scope enforcement is implemented.
- Membership creation and revocation require authorized administrator access.
- Revoked memberships no longer pass scope checks.

Result: PASS.

## Audit and version integrity

- Audit and record-version writes use a single transaction.
- A PostgreSQL rollback probe covers transaction integrity.
- Document upload/download audit events were verified through HTTP integration tests.
- Category mutation regression verifies matching audit and version rows.
- Authorized history retrieval and unauthorized history denial are HTTP-tested.

## Overall status

P01 correction validation completed in the uncommitted worktree.

- Tested worktree HEAD: `581a71ad959ab257f8f38182708f7a60043fff4b`
- Full automated suite: **30 passed, 1 warning**.
- P01-C01: PASS.
- P01-C02: PASS.
- P01-C03: PASS.
- Protected-document access: PASS.
- Cross-organization isolation: PASS.
- Role and scoped authorization: PASS.
- Audit/version transaction rollback probe: PASS.
- P01 formal acceptance remains pending until the submission evidence is reviewed and approved.
