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
