# P01 Phase-Gap Analysis

This register distinguishes active P01 acceptance defects from future-phase
product functionality and advisory UI enhancements.

## Active P01 acceptance defects

| ID | Reference | Expected behavior | Current status | Gap | Proposed correction | Disposition |
|---|---|---|---|---|---|---|
| P01-C01 | P01 organization visibility and SS-AC cross-organization isolation | `GET /api/v1/organizations` returns only organizations discoverable through active authenticated memberships | Corrected | Listing previously returned every active organization | Filter the organization query by active memberships for the authenticated `sub` | P01 defect; corrected and HTTP-tested |
| P01-C02 | P01 transactional audit/versioning | Master-data mutations create matching audit and version rows in the same SQL transaction | Corrected for implemented P01 mutations | Several create/update paths committed only the entity | Shared audit helper added to organization, BU, site, category, item/service, supplier and supplier-scope mutation paths | P01 defect; corrected and HTTP/unit-tested |
| P01-C03 | P01 historical retrieval and authorization | Authorized auditor or permitted role retrieves accurate history; unauthorized and cross-organization access denied | Corrected | History join used to fail on PostgreSQL and HTTP behavior lacked independent evidence | Replaced join with correlated existence check and added authorized/denied HTTP regression tests | P01 defect; corrected and HTTP-tested |

## Future-phase functionality

| ID | Reference | Expected behavior or experience | Current status | Gap | Disposition |
|---|---|---|---|---|---|
| GAP-P02-01 | Procurement demand and sourcing lifecycle | Demand capture, sourcing, RFx/RFQ/RFP and tender workflows | Not implemented | Outside P01 foundational scope | Future phase; do not implement during P01 closure |
| GAP-P02-02 | Confidential bid management | Bid submission, controlled opening and evaluation | Not implemented | Outside P01 foundational scope | Future phase; do not implement during P01 closure |
| GAP-P02-03 | Award governance | Award approvals and contracts/purchasing handoff | Not implemented | Outside P01 foundational scope | Future phase; do not implement during P01 closure |
| GAP-P02-04 | Supplier operational intelligence | Performance, analytics and operational dashboards | Not implemented | Outside P01 foundational scope | Future phase; do not implement during P01 closure |

## UI/UX alignment

| ID | Reference | Expected direction | Current status | Gap | Disposition |
|---|---|---|---|---|---|
| GAP-UX-01 | Enterprise UI/UX reference | Cohesive navigation and management workspaces by P11 | Existing static P01 interface is foundation-level | Full enterprise navigation and dashboards are not present | Advisory enhancement; not mandatory P01 screen-by-screen redesign |
| GAP-UX-02 | Enterprise UI/UX reference | Actionable dashboards and clear workflow states | Not implemented | Future lifecycle and UX functionality is absent | Advisory enhancement for later implementation phases |

