# P00 — Validation Evidence

**Date:** 2026-11-30
**Phase:** P00 — Foundation
**Repository:** https://github.com/Shrijitvivek/strategic-sourcing-supplier-management
**Branch:** `main`
**Tested commit:** `64fcc0c362d7fba39d5ad96b1c5b1813b19a2374`
**Commit message:** `P00: Add sourcing platform foundation`

## 1. Environment

| Component | Verified version |
|---|---|
| Operating system | Ubuntu 24.04.5 LTS |
| .NET SDK | 10.0.404 |
| Python | 3.12.8 |
| Git | 2.43.0 |
| Docker CLI | 29.1.3 |
| Docker Engine | 29.1.3 |
| Node.js | 22.20.0 |

## 2. Source and archive

- Git branch: `main`
- Tested commit: `64fcc0c362d7fba39d5ad96b1c5b1813b19a2374`
- Remote: `origin`
- Remote URL: `https://github.com/Shrijitvivek/strategic-sourcing-supplier-management.git`
- Initial source archive SHA-256: `6442ebb26831ff4784d8a71054ecf734f3707c80c90e939ff082554d4d46dc2f`

## 3. Build and publish validation

| Check | Command | Result |
|---|---|---|
| Restore | `dotnet restore Sourcing.slnx` | PASS |
| Release build | `dotnet build Sourcing.slnx --configuration Release --no-restore` | PASS — zero warnings and errors |
| Publish | `dotnet publish src/Sourcing.Web/Sourcing.Web.csproj --configuration Release --no-restore --output ./artifacts/publish` | PASS |
| JavaScript syntax | `node --check src/Sourcing.Web/wwwroot/platform.js` | PASS |

## 4. Application smoke validation

The published application was launched using:

```bash
cd artifacts/publish
dotnet Sourcing.Web.dll --urls http://localhost:5080
```

Smoke test:

```bash
python3 scripts/smoke.py http://127.0.0.1:5080
```

**Result:** PASS

```text
PASS: liveness, platform metadata, UI and assets, sourcing-event route returns 404
```

Verified responses:

| Endpoint | Expected/observed result |
|---|---|
| `GET /health/live` | `200 OK`, healthy response |
| `GET /api/v1/platform` | `200 OK`, correct P00 platform metadata |
| `GET /` | `200 OK`, page HTML served |
| `GET /platform.css` | `200 OK`, CSS served |
| `GET /platform.js` | `200 OK`, JavaScript served |
| `GET /api/v1/sourcing-events` | `404 Not Found` |

Platform metadata returned:

```json
{
  "product": "Strategic Sourcing & Supplier Management",
  "phase": "P00",
  "profile": "foundation",
  "version": "0.1.0"
}
```

## 5. Browser status and recovery validation

The application was opened in Chrome.

Observed checks:

- Normal state displayed `Foundation online`.
- Liveness and platform metadata requests returned HTTP 200.
- Chrome DevTools request blocking was used to block `/health/live`.
- The page displayed `Status unavailable` while the liveness request was blocked.
- Platform metadata remained available.
- After unblocking the request and refreshing, the normal status returned.

**Result:** PASS — normal, failure, and recovery behaviour observed.

**Evidence limitation:** Browser screenshots have not yet been saved into this repository. Add the relevant screenshots before final phase review.

## 6. Docker validation

Docker image build:

```bash
docker build -t strategic-sourcing:p00 .
```

**Result:** PASS

- Image tag: `strategic-sourcing:p00`
- Image ID: `44b61ae3e44a`

Container launch:

```bash
docker run -d \
  --name strategic-sourcing-p00 \
  -p 127.0.0.1:5080:8080 \
  strategic-sourcing:p00
```

Container smoke test:

```bash
python3 scripts/smoke.py http://127.0.0.1:5080
```

**Result:** PASS

```text
PASS: liveness, platform metadata, UI and assets, sourcing-event route returns 404
```

Container logs showed the application listening on port 8080 and successful health, metadata, page, CSS, and JavaScript requests. The sourcing-events route returned 404 as expected.

A Docker legacy-builder deprecation warning was reported during the image build; the build itself succeeded.

## 7. Validation summary

| Validation area | Status | Notes |
|---|---|---|
| .NET restore/build/publish | PASS | Release build completed |
| Application smoke test | PASS | Required endpoints and assets checked |
| Browser normal state | PASS | Normal status displayed |
| Browser failure/recovery | PASS | Failure and recovery observed |
| Docker image build | PASS | Image created |
| Docker container smoke test | PASS | Smoke script passed |
| Browser evidence files | NOT YET SAVED | Screenshots still need to be committed |
| Fresh Repomix snapshot | NOT RUN | To be generated after this evidence record is added |

## 8. Outstanding evidence and review

Before requesting formal P00 review:

1. Save the browser normal-state and failure/recovery screenshots under `docs/evidence/`.
2. Generate a fresh Repomix snapshot from the final tested source.
3. Verify the Git working tree, commit the evidence files, and push them to `origin/main`.
4. Update this record with the final evidence filenames and snapshot details.
5. Submit the complete evidence for designated reviewer acceptance.

**Current assessment:** Validation checks passed, but P00 is **not yet formally closed**. Browser screenshots, the fresh source snapshot, and reviewer acceptance remain outstanding.
