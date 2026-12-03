# P01 — Organization, Buying Unit and Site Management

## Implemented
- Organization creation and active organization listing.
- Buying unit creation and listing scoped to organization.
- Site creation and listing scoped to buying unit and organization.
- Duplicate code protection through database constraints.
- Validation that buying units belong to the requested organization.
- API router registered before the static file mount.

## Validation
- Python compilation: passed.
- OpenAPI route registration: passed.
- BUY-A creation: HTTP 200.
- BUY-B creation: HTTP 200.
- SITE-A creation under BUY-A: HTTP 200.
- SITE-B creation under BUY-B: HTTP 200.

## Test records
- Organization: 3f495c44-df6f-4a2f-9ccf-3306f4913ed0
- BUY-A: d4e54469-4f07-4482-8ea5-137add2ae6e4
- BUY-B: 358ae331-8e85-4605-a165-c2f3e82c08ec
- SITE-A: aaede678-3646-4195-ba34-6097b8663ad1
- SITE-B: 4f9daaa0-71a6-44ec-acfd-e7605fc11aad
