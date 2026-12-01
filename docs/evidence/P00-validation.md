# P00 — Validation Evidence

**Date:** 2026-11-30
**Phase:** P00 — Foundation
**Repository:** https://github.com/Shrijitvivek/strategic-sourcing-supplier-management
**Branch:** `main`

## 1. Revision identification

| Revision | Commit | Purpose |
|---|---|---|
| Tested application revision | `64fcc0c362d7fba39d5ad96b1c5b1813b19a2374` | `P00: Add sourcing platform foundation` |
| Previously committed evidence revision | `e6cf5eae38ff564c4733653677cab522ae211a82` | `P00: Add validation evidence and source snapshot` |

The application build, publish, smoke, browser and Docker checks documented below apply to the tested application revision `64fcc0c362d7fba39d5ad96b1c5b1813b19a2374`.

The subsequent evidence revision added documentation and evidence files. A comparison of `src/` between the tested application revision and the previously committed evidence revision showed no application source changes.

The evidence correction is documentation-only. Its final commit is identifiable from the Git history accompanying this submission.

## 2. Environment

| Component | Verified version |
|---|---|
| Operating system | Ubuntu 24.04.5 LTS |
| .NET SDK | 10.0.404 |
| Python | 3.12.8 |
| Git | 2.43.0 |
| Docker CLI | 29.1.3 |
| Docker Engine | 29.1.3 |
| Node.js | 22.20.0 |
| Repomix | 1.19.0 |

## 3. Source and archive

- Git branch: `main`
- Remote: `origin`
- Remote URL: `https://github.com/Shrijitvivek/strategic-sourcing-supplier-management.git`
- Tested application commit: `64fcc0c362d7fba39d5ad96b1c5b1813b19a2374`
- Initial source archive SHA-256: `6442ebb26831ff4784d8a71054ecf734f3707c80c90e939ff082554d4d46dc2f`

## 4. Build and publish validation

| Check | Command | Result |
|---|---|---|
| Restore | `dotnet restore Sourcing.slnx` | PASS |
| Release build | `dotnet build Sourcing.slnx --configuration Release --no-restore` | PASS — zero warnings and errors |
| Publish | `dotnet publish src/Sourcing.Web/Sourcing.Web.csproj --configuration Release --no-restore --output ./artifacts/publish` | PASS |
| JavaScript syntax | `node --check src/Sourcing.Web/wwwroot/platform.js` | PASS |

## 5. Application HTTP smoke validation

The published application was launched using:

```bash
cd artifacts/publish
dotnet Sourcing.Web.dll --urls http://localhost:5080
```

The following HTTP checks were performed:

| Endpoint / Check | Expected result | Observed result |
|---|---|---|
| `/health/live` | HTTP 200, Healthy | PASS |
| `/api/v1/platform` | Platform metadata returned | PASS |
| `/` | Foundation page returned with `id="refresh"` | PASS |
| `/platform.css` | CSS asset returned | PASS |
| `/platform.js` | JavaScript asset returned | PASS |
| `/api/v1/sourcing-events` | HTTP 404 — route not implemented in P00 | PASS |

**HTTP smoke test: PASS**

## 6. Browser Validation

**Status: PASS**

Verified the published application in Chrome.

- Normal state: Foundation page loaded successfully and displayed Phase P00 and Version 0.1.0.
- Failure state: Blocked `/health/live` through Chrome DevTools Network Request Blocking. The health endpoint became unavailable while platform metadata remained accessible.
- Recovery: Removed the request-blocking rule and refreshed the page. The health endpoint recovered successfully.

Screenshots:
- `docs/evidence/P00-browser-normal.png`
- `docs/evidence/P00-browser-failure.png`

## 7. Docker Validation

**Status: PASS**

- Docker image built successfully using `docker build -t strategic-sourcing:p00 .`.
- Container started successfully with port mapping to `localhost:5080`.
- Application was accessible through the browser.
- Docker container smoke test completed successfully.

Docker image ID: `44b61ae3e44a`

## 8. Validation Summary

| Validation | Result |
|---|---|
| .NET restore | PASS |
| Release build | PASS |
| Release publish | PASS |
| HTTP smoke test | PASS |
| Browser normal state | PASS |
| Browser failure and recovery | PASS |
| Docker image build | PASS |
| Docker container smoke test | PASS |
| JavaScript syntax check | PASS |
| Repomix snapshot generation | PASS |

No application code changes were made after the successful validation run. The remaining changes are documentation and evidence reconciliation only.

## 9. Evidence and Outstanding Items

**Application revision tested:**

`64fcc0c362d7fba39d5ad96b1c5b1813b19a2374`

**Previous evidence commit:**

`e6cf5eae38ff564c4733653677cab522ae211a82`

**Repomix snapshot:**

- File: `docs/evidence/P00-repomix-output.md`
- SHA-256: `1492bb6382ef4f0ac8b91c25334f44a017cb0e3cced874f59a6908d07578c022`
- Tool: Repomix v1.19.0
- Generated: 2026-11-30 16:20:53 +05:30
- Included source: 12 files, 3,198 tokens, 12,372 characters.
- Excluded: The Repomix output itself and `docs/evidence/P00-validation.md`.
- Binary screenshots are retained separately in `docs/evidence/`.

The browser screenshots document the normal and failure states. Recovery was verified by removing the blocking rule and refreshing the application.

**Outstanding items:**
- Commit and push the corrected evidence documentation and regenerated Repomix snapshot.
- Submit the exact final evidence commit for reviewer acceptance.

**Disposition: PENDING REVIEWER ACCEPTANCE**

P00 implementation and validation are complete. No new functionality or scope changes are required. P01 remains pending formal P00 acceptance.
---

## 10. Approved Python/FastAPI Runtime Migration

**Date:** 2026-12-01

**Reason:** The project lead approved trying Python and confirmed that the end result is more important than the technology stack.

The original accepted P00 Git history is preserved. This section records a subsequent runtime migration and its independent validation; it does not alter the historical .NET validation results above.

### Runtime

| Component | Version / Detail |
|---|---|
| Python | 3.12.8 |
| FastAPI | 0.165.0 |
| Uvicorn | 0.55.0 |
| Docker base image | python:3.12-slim |
| Application module | src/Sourcing.Web/main.py |
| Dependencies | requirements.txt |

The existing frontend files were reused without modification:
- src/Sourcing.Web/wwwroot/index.html
- src/Sourcing.Web/wwwroot/platform.css
- src/Sourcing.Web/wwwroot/platform.js

### Python HTTP Validation

The FastAPI application was launched with Uvicorn on port 5080.

| Endpoint / Check | Expected result | Observed result |
|---|---|---|
| `/health/live` | HTTP 200, Healthy | PASS |
| `/api/v1/platform` | Original P00 metadata and version 0.1.0 | PASS |
| `/` | Original foundation HTML | PASS |
| `/platform.css` | HTTP 200, CSS served | PASS |
| `/platform.js` | HTTP 200, JavaScript served | PASS |
| `/api/v1/sourcing-events` | HTTP 404 | PASS |

Python syntax validation:
`python -m py_compile src/Sourcing.Web/main.py` — PASS.

### Browser Validation

| Scenario | Observed result |
|---|---|
| Normal state | Foundation online, P00, version 0.1.0 |
| Health-check failure | Status unavailable; phase and version displayed as — |
| Recovery | Foundation online after removing request blocking and refreshing |

**Browser validation: PASS**

### Docker Validation

- Image built: `sourcing-p00:python`
- Image ID: `sha256:d8a8ef6c74f36aed0795ebf70cad1346b527edb4d56124b6e1fae3fd24c770ee`
- Container started: `sourcing-p00-python`
- Port mapping: host 5080 to container 8080
- Base image: `python:3.12-slim`

| Check | Observed result |
|---|---|
| Docker image build | PASS |
| Container startup | PASS |
| `/health/live` | HTTP 200, Healthy |
| `/api/v1/platform` | HTTP 200, correct metadata |
| `/` | HTTP 200, HTML served |
| `/platform.css` | HTTP 200 |
| `/platform.js` | HTTP 200 |
| `/api/v1/sourcing-events` | HTTP 404 |
| Browser access through Docker | Foundation online, P00, version 0.1.0 |

**Docker validation: PASS**

### Migration Evidence Status

The original accepted P00 commits remain unchanged. The Python/FastAPI migration is a subsequent source revision and must be reviewed as such.

The migration validation above records the checks actually performed. A new Git commit and updated source snapshot are still required before submitting this revision for review.

### Python Source Snapshot

- Snapshot: `docs/evidence/P00-repomix-python-output.md`
- Repomix version: `1.19.0`
- Files packed: 14
- Tokens: 3,386
- Security scan: PASS
- SHA-256: `8ddd7979361d84c912afc97277f58d6fd569f8977a1ca7b4c78d38d644fba81e`
