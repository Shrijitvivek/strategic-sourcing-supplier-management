# Strategic Sourcing & Supplier Management

**Project 04 · P01 preparation**
Version 0.1.0 · Python/FastAPI implementation baseline

## Active Technology Stack

The active application runtime is Python 3.12 with FastAPI and Uvicorn.

- Backend: Python 3.12 + FastAPI
- Application server: Uvicorn
- Database direction: PostgreSQL + SQLAlchemy 2.x
- Database migrations: Alembic
- Automated testing: pytest + HTTPX
- Deployment: Docker
- Frontend: Existing HTML, CSS and JavaScript implementation

The database and testing components are approved architectural choices but are not yet implemented in the P00 foundation.

## Run locally

Create and activate a virtual environment:

```sh
python3 -m venv my_venv
source my_venv/bin/activate
```

Install dependencies:

```sh
pip install -r requirements.txt
```

Start the application from the repository root:

```sh
uvicorn main:app --app-dir src/Sourcing.Web --host 127.0.0.1 --port 5080
```

Open http://127.0.0.1:5080.

## Foundation endpoints

| Endpoint | Purpose |
|---|---|
| `GET /health/live` | Application liveness |
| `GET /api/v1/platform` | Platform metadata |
| `/` | Existing static frontend |

Business APIs and database-backed procurement operations are introduced in their respective approved phases.

## Docker

Build the image:

```sh
docker build -t sourcing-p00:python .
```

Run the container:

```sh
docker run --rm -p 127.0.0.1:5080:8080 sourcing-p00:python
```

The application listens on port 8080 inside the container and is exposed on port 5080 on the host.

## Project architecture and phase boundaries

The project supports two procurement profiles:

- Multi-site manufacturer sourcing materials.
- Facilities services operator sourcing contracted services.

The planned lifecycle covers demand intake, supplier qualification, RFx, restricted bid receipt and opening, evaluation, awards, contracts, purchasing handoff and performance.

P00 establishes the application foundation. P01 establishes scoped procurement records, organization structure, reference data, access controls and audit foundations.

Implementation must preserve the approved business requirements, phase sequence, validation procedures and engineering guardrails.

## Architecture decisions

The Python/FastAPI architecture has been approved for the Project 04 reference implementation.

The original accepted .NET baseline remains preserved in Git history.

SS-OQ-01 identity and authorization policies have been approved for P01. Implementation must follow the approved organization, buying-unit, site, role, supplier identity and protected-document access decisions.

Technology-specific implementation guidance must remain aligned with the approved architecture. Any deviation affecting business behavior requires review before implementation.

## Verification and evidence

Each phase must retain:

- Exact tested Git commit.
- Relevant test commands and actual results.
- Database migration and readback evidence where applicable.
- Access-control and audit validation.
- Corrected defects and retest results.
- Fresh sanitized Repomix source snapshot with tool version and SHA-256.

P01/V01 must demonstrate organization and site isolation, authorization enforcement, protected artifact access, migration verification and historical audit preservation.

## Historical implementation

The original P00 implementation used ASP.NET Core 10 and remains preserved in Git history as the accepted .NET baseline.

The subsequent Python/FastAPI migration and its supporting evidence are also retained in Git history.

The active runtime is Python/FastAPI, subject to the approved phase architecture and engineering decisions.