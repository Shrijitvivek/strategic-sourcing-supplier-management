# P01 — Architecture and Owner Decision Addendum

**Version:** 1.0.0
**Status:** Approved with conditions
**Project:** Project 04 — Strategic Sourcing & Supplier Management
**Phase:** P01
**Architecture approval:** Python/FastAPI approved
**Identity decision:** SS-OQ-01 approved

## 1. Approved Technology Stack

- Python 3.12
- FastAPI
- Uvicorn
- PostgreSQL
- SQLAlchemy 2.x
- Alembic
- pytest and HTTPX
- Docker
- Existing frontend implementation preserved

The original accepted .NET baseline remains traceable in Git history.

## 2. Organization Structure

- One organization may own multiple buying units.
- One buying unit may own multiple sites.
- Each site belongs to one owning buying unit for P01.
- Organization, buying-unit and site records use durable internal identifiers.
- Business codes, names and addresses may change without breaking historical references.
- Deactivation preserves historical records and audit history.
- Organization Administrators manage structure only within their authorized organization.

## 3. Internal Roles

Approved initial roles:

- Organization Administrator
- Procurement Manager
- Procurement Officer
- Master Data Steward
- Auditor
- Read-Only User

Implement explicit permissions for create, read, update, deactivate, access administration, export and audit visibility.

Role membership alone does not bypass organization, buying-unit or site restrictions.

## 4. Supplier Identity

- Supplier records are organization-scoped.
- Use durable internal supplier identifiers and organization-level duplicate checks.
- Supplier identity in one organization does not grant access in another.
- Supplier administration requires explicit internal authorization.
- Supplier portal and self-service functionality remain outside P01.

## 5. Scope and Access Restrictions

- Cross-organization access is denied by default.
- Multiple-organization membership requires separate explicit memberships.
- Multiple buying-unit or site access requires corresponding grants.
- Organization Administrators may approve grants only within their organization.
- Revoked permissions must become ineffective for subsequent protected operations.
- Enforce authorization server-side on reads, writes, reports, exports and protected artifact retrieval.
- Client-supplied organization or site identifiers are not authorization evidence.

## 6. Protected Supplier Documents

- Supplier identity evidence, commercial information, qualification documents and sensitive submissions are private by default.
- Upload, read, download, modification and administrative operations require explicit authorization.
- Document access respects organization scope and applicable business permissions.
- Record relevant access attempts and successful protected operations in audit evidence.
- Protected files must not be exposed through unrestricted static URLs.
- A complete supplier document management workflow is outside P01.

P01/V01 may use a controlled fixture or existing authorized artifact mechanism to demonstrate access controls.

## Demo Identity and Test Tokens

Production environments must configure `JWT_SECRET` with a secret supplied by their
deployment secret manager. Test tokens may be issued only in development by
generating an HS256 JWT with the same `JWT_SECRET` and required `sub` and `exp`
claims. A documented local example is:

```sh
JWT_SECRET='local-only-secret' python -c "import os,jwt,time; print(jwt.encode({'sub':'test-user','exp':int(time.time())+3600},os.environ['JWT_SECRET'],algorithm='HS256'))"
```

Never use a demo secret or test token in production. The JWT role is not trusted;
role and scope are always resolved from active `memberships` rows for `sub`.

## 7. Identity Integration and Audit

- Use verified identities and server-enforced permission grants.
- Keep identity-provider integration configurable.
- Do not trust arbitrary client-supplied identity headers or scope claims.
- Do not introduce a custom production password-management system.
- Audit records must capture actor, role, organization, affected scope, action, timestamp, relevant version and reason.
- Preserve historical audit records after master-data updates and deactivation.
- Document the selected demo identity mechanism and its limitations before implementing protected endpoints.

## 8. P01/V01 Validation

Retain the original P01/V01 acceptance criteria.

Validate:

1. BUY-A and BUY-B with independent scope.
2. Identical external item codes without cross-organization collisions.
3. Authorized reads and writes.
4. Unauthorized organization and site access denial.
5. Protected artifact access denial.
6. Scope manipulation attempts.
7. Revoked permission enforcement.
8. Historical reference and audit preservation.
9. Repeatable database migrations and durable readback.

Retain commands, actual outcomes, role/permission matrix, database evidence, exact tested commit and fresh sanitized Repomix.

## 9. Phase Boundaries

P01 establishes scoped procurement records and their access foundations.

Do not introduce live ERP synchronization, bid opening, supplier portal workflows or later-phase sourcing functionality.

All approved SS-BR, SS-AC and SS-G requirements remain applicable.

Any technical deviation affecting approved application behavior requires review before implementation.
