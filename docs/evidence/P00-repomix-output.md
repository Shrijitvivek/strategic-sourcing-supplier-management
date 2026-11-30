This file is a merged representation of a subset of the codebase, containing files not matching ignore patterns, combined into a single document by Repomix.

# File Summary

## Purpose
This file contains a packed representation of a subset of the repository's contents that is considered the most important context.
It is designed to be easily consumable by AI systems for analysis, code review,
or other automated processes.

## File Format
The content is organized as follows:
1. This summary section
2. Repository information
3. Directory structure
4. Repository files (if enabled)
5. Multiple file entries, each consisting of:
  a. A header with the file path (## File: path/to/file)
  b. The full contents of the file in a code block

## Usage Guidelines
- This file should be treated as read-only. Any changes should be made to the
  original repository files, not this packed version.
- When processing this file, use the file path to distinguish
  between different files in the repository.
- Be aware that this file may contain sensitive information. Handle it with
  the same level of security as you would the original repository.

## Notes
- Some files may have been excluded based on .gitignore rules and Repomix's configuration
- Binary files are not included in this packed representation. Please refer to the Repository Structure section for a complete list of file paths, including binary files
- Files matching these patterns are excluded: docs/evidence/P00-repomix-output.md
- Files matching patterns in .gitignore are excluded
- Files matching default ignore patterns are excluded
- Files are sorted by Git change count (files with more changes are at the bottom)

# Directory Structure
````
docs/
  evidence/
    P00-browser-failure.png
    P00-browser-normal.png
    P00-validation.md
scripts/
  smoke.py
src/
  Sourcing.Web/
    wwwroot/
      index.html
      platform.css
      platform.js
    Program.cs
    Sourcing.Web.csproj
.dockerignore
.gitignore
Dockerfile
global.json
README.md
Sourcing.slnx
````

# Files

## File: docs/evidence/P00-validation.md
````markdown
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
````

## File: scripts/smoke.py
````python
"""Check the foundation contracts against an already running local host."""

import argparse
import json
from urllib.error import HTTPError
from urllib.request import urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_url", nargs="?", default="http://127.0.0.1:5080")
    base_url = parser.parse_args().base_url.rstrip("/")

    def get(path):
        with urlopen(base_url + path, timeout=5) as response:
            return response.headers.get_content_type(), response.read()

    content_type, health = get("/health/live")
    if content_type != "text/plain" or health.decode().strip() != "Healthy":
        raise RuntimeError("Unexpected liveness response")

    content_type, metadata = get("/api/v1/platform")
    expected = {
        "product": "Strategic Sourcing & Supplier Management",
        "phase": "P00",
        "profile": "foundation",
        "version": "0.1.0",
    }
    if content_type != "application/json" or json.loads(metadata) != expected:
        raise RuntimeError("Unexpected platform metadata")

    content_type, page = get("/")
    if content_type != "text/html" or b'id="refresh"' not in page:
        raise RuntimeError("Status page is unavailable")
    for path, media_types in [
        ("/platform.css", {"text/css"}),
        ("/platform.js", {"text/javascript", "application/javascript"}),
    ]:
        content_type, asset = get(path)
        if content_type not in media_types or not asset:
            raise RuntimeError(f"Invalid asset response: {path}")

    try:
        get("/api/v1/sourcing-events")
    except HTTPError as error:
        if error.code != 404:
            raise
    else:
        raise RuntimeError("Expected a 404 for the sourcing-event route")

    print("PASS: liveness, platform metadata, UI and assets, sourcing-event route returns 404")


if __name__ == "__main__":
    main()
````

## File: src/Sourcing.Web/wwwroot/index.html
````html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>System status | Strategic Sourcing &amp; Supplier Management</title>
  <link rel="stylesheet" href="/platform.css">
  <script src="/platform.js" defer></script>
</head>
<body>
  <main>
    <p class="product">Strategic Sourcing &amp; Supplier Management</p>
    <h1>System status</h1>
    <section class="panel" aria-label="Foundation health">
      <div class="result" role="status" aria-atomic="true">
        <h2 id="status" data-state="pending">Checking system</h2>
        <p id="detail">Connecting to the platform and checking its liveness.</p>
      </div>
      <dl>
        <div><dt>Phase</dt><dd id="phase">—</dd></div>
        <div><dt>Version</dt><dd id="version">—</dd></div>
      </dl>
      <button id="refresh" type="button">Refresh status</button>
      <noscript>Enable JavaScript to check live status.</noscript>
    </section>
  </main>
</body>
</html>
````

## File: src/Sourcing.Web/wwwroot/platform.css
````css
:root {
  color-scheme: light;
  font-family: system-ui, sans-serif;
  color: #172923;
  background: #f3f6f1;
  --muted: #42594f;
  --border: #d3ddd5;
  --accent: #16543f;
}
*, *::before, *::after { box-sizing: border-box; }
body { margin: 0; }
main { max-width: 52rem; margin-inline: auto; padding: clamp(1.25rem, 6vw, 4rem); }
.product { color: var(--accent); font-weight: 650; margin: 0 0 0.5rem; }
h1 { font-size: clamp(2rem, 6vw, 3.5rem); line-height: 1.05; margin: 0 0 1.5rem; }
.panel {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 1rem;
  padding: clamp(1rem, 4vw, 2rem);
}
h2 { margin: 0 0 0.35rem; font-size: 1.25rem; }
h2[data-state="ready"] { color: var(--accent); }
h2[data-state="error"] { color: #932a21; }
.result p { margin: 0; line-height: 1.5; color: var(--muted); }
dl {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(7rem, 1fr));
  gap: 1rem;
  border-block: 1px solid var(--border);
  margin: 1.5rem 0;
  padding: 1rem 0;
}
dt { color: var(--muted); font-size: 0.875rem; }
dd { font-weight: 650; margin: 0.25rem 0 0; }
button {
  min-height: 2.75rem;
  padding: 0.5rem 1rem;
  border: 1px solid transparent;
  border-radius: 0.5rem;
  background: var(--accent);
  color: #fff;
  font: inherit;
  font-weight: 650;
  cursor: pointer;
}
button:disabled { opacity: 0.7; cursor: wait; }
button:focus-visible { outline: 3px solid #245ea3; outline-offset: 3px; }
noscript { display: block; margin-top: 1rem; }
````

## File: src/Sourcing.Web/wwwroot/platform.js
````javascript
"use strict";

const status = document.getElementById("status");
const detail = document.getElementById("detail");
const phase = document.getElementById("phase");
const version = document.getElementById("version");
const refresh = document.getElementById("refresh");

async function checkStatus() {
  refresh.disabled = true;
  status.dataset.state = "pending";
  status.textContent = "Checking system";
  detail.textContent = "Connecting to the platform and checking its liveness.";
  phase.textContent = "—";
  version.textContent = "—";

  try {
    const options = { cache: "no-store", signal: AbortSignal.timeout(5000) };
    const [health, metadata] = await Promise.all([
      fetch("/health/live", options),
      fetch("/api/v1/platform", options),
    ]);
    if (!health.ok || !metadata.ok) {
      throw new Error("System check failed");
    }

    const platform = await metadata.json();
    if (typeof platform.phase !== "string" || typeof platform.version !== "string") {
      throw new Error("Platform metadata is incomplete");
    }

    phase.textContent = platform.phase;
    version.textContent = platform.version;
    status.dataset.state = "ready";
    status.textContent = "Foundation online";
    detail.textContent = "The application responded to both checks.";
  } catch {
    status.dataset.state = "error";
    status.textContent = "Status unavailable";
    detail.textContent = "The application could not complete both checks. Refresh status to try again.";
  } finally {
    refresh.disabled = false;
  }
}

refresh.addEventListener("click", checkStatus);
checkStatus();
````

## File: src/Sourcing.Web/Program.cs
````csharp
var builder = WebApplication.CreateBuilder(args);
builder.Services.AddHealthChecks();

var app = builder.Build();
app.UseDefaultFiles();
app.UseStaticFiles();

app.MapHealthChecks("/health/live");
app.MapGet("/api/v1/platform", () => TypedResults.Ok(new
{
    product = "Strategic Sourcing & Supplier Management",
    phase = "P00",
    profile = "foundation",
    version = typeof(Program).Assembly.GetName().Version?.ToString(3)
}));

app.Run();
````

## File: src/Sourcing.Web/Sourcing.Web.csproj
````
<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <Version>0.1.0</Version>
  </PropertyGroup>
</Project>
````

## File: .dockerignore
````
**/bin
**/obj
artifacts
.git
.env
````

## File: .gitignore
````
bin/
obj/
artifacts/
.vs/
.env

# Generated build and publish files
artifacts/
**/bin/
**/obj/
````

## File: Dockerfile
````dockerfile
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /source
COPY global.json ./
COPY src/Sourcing.Web/Sourcing.Web.csproj src/Sourcing.Web/
RUN dotnet restore src/Sourcing.Web/Sourcing.Web.csproj
COPY src/Sourcing.Web/ src/Sourcing.Web/
RUN dotnet publish src/Sourcing.Web/Sourcing.Web.csproj -c Release -o /out --no-restore

FROM mcr.microsoft.com/dotnet/aspnet:10.0
WORKDIR /app
COPY --from=build /out ./
USER app
EXPOSE 8080
ENTRYPOINT ["dotnet", "Sourcing.Web.dll"]
````

## File: global.json
````json
{
  "sdk": {
    "version": "10.0.404",
    "rollForward": "latestFeature"
  }
}
````

## File: README.md
````markdown
# Strategic Sourcing & Supplier Management · P00

Version 0.1.0 · Engineering foundation for review

The ASP.NET Core 10 host serves a system status page, process liveness at `GET /health/live` and platform metadata at `GET /api/v1/platform`. Business APIs start in later phases.

## Run and verify

Use .NET SDK 10.0.404 or a compatible newer .NET 10 feature band. From the extracted root:

```sh
dotnet build Sourcing.slnx -c Release
dotnet run --project src/Sourcing.Web -c Release -- --urls http://127.0.0.1:5080
```

Open http://127.0.0.1:5080 and run `python3 scripts/smoke.py` in a second terminal from the source root. Smoke checks the foundation status, product identity, page assets and expected absent sourcing-event route.

For a publish rehearsal, run `dotnet publish src/Sourcing.Web -c Release --no-build -o artifacts/publish`. From the publish folder run `dotnet Sourcing.Web.dll --urls http://127.0.0.1:5080` and repeat smoke. If a container engine is available, run `docker build -t strategic-sourcing:p00 .` and `docker run --rm -p 127.0.0.1:5080:8080 strategic-sourcing:p00` from the source root and repeat smoke.

## Product handoff

Proposed profiles are a multi-site manufacturer sourcing materials and a facilities services operator sourcing contracted services. The planned lifecycle spans demand intake, supplier qualification, RFx, restricted bid receipt and opening, evaluation, awards, contracts, purchasing handoff and performance. The baseline contains only host behavior and uses no customer records, database, credentials or integrations. Sets 01–05 supply design and acceptance for later work.

This baseline reuses the established Field Service host pattern. Review this exact archive and source revision before implementation. Generate verified source evidence for P01 once the foundation is accepted.

## Verification record

| Check | Result |
|---|---|
| SDK 10.0.404, Release build | Passed with zero warnings and errors |
| Publish and boot from published output | Passed |
| HTTP smoke against published host | Passed |
| JavaScript syntax | Passed |
| Browser visual/accessibility check | Pending. Chromium could not start in the execution environment. |
| Container image and runtime | Pending. A container engine was unavailable. |
````

## File: Sourcing.slnx
````
<Solution>
  <Folder Name="/src/">
    <Project Path="src/Sourcing.Web/Sourcing.Web.csproj" />
  </Folder>
</Solution>
````
