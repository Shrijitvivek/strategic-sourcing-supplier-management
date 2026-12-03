P01 — Role-Based Access Control and Scoped Permissions
Implemented
- Membership assignment within an organization.
- Supported roles: admin, buyer, approver and viewer.
- Organization, buying-unit and site scope validation.
- Membership listing by organization.
- Access-check endpoint for role and scope.
- Duplicate membership rejection.
Validation
- Python compilation: passed.
- Membership creation: HTTP 200.
- BUY-A buyer access: allowed.
- BUY-B access for BUY-A buyer: denied.
Test records
- Organization: 3f495c44-df6f-4a2f-9ccf-3306f4913ed0
- BUY-A membership: 075499ed-b2fa-4d81-9acb-f1ec0e30fe16
- BUY-A: allowed
- BUY-B: denied
Limitation
The current access-check endpoint is a demonstration of scoped membership logic. Production authentication and enforcement on protected business endpoints are still required.
