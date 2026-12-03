# P01/V01 — Validation and Acceptance Evidence

## Organization isolation
- Created independent ORG-A and ORG-B.
- Created separate purchasing units.
- Reused external item code LAP-001 in both organizations successfully.
- ORG-A item listing returned only its own Laptop record.
- ORG-B item listing returned only its own Laptop B record.
- Result: PASS.

## Scoped access
- Tested buyer-a against ORG-B using the membership access-check endpoint.
- Access denied: {"allowed": false}.
- Result: PASS for demonstration membership logic.
- Limitation: caller supplies user_id; production authentication and enforcement on protected APIs are not implemented.

## Audit and version history
- Record version 2 created successfully.
- Version ID: bd559762-eee9-40e8-96c9-50f19446e6a9
- Audit ID: cafb634a-9cff-4822-9bc6-f6fccf51af24
- Result: record creation PASS.
- History/list retrieval returned empty before this new event; retrieval after creation still needs verification.

## Protected-document access
- No protected-document API or authorization enforcement was found in the current application.
- Result: NOT IMPLEMENTED / acceptance gap.

## Automated tests
- No automated test files were present in the tests directory.
- Previous pytest run reported no tests collected.

## Remaining acceptance gaps
- Integrate authenticated identity and membership enforcement into protected business endpoints.
- Implement protected-document access controls and BUY-A/BUY-B document isolation tests.
- Automatically create audit/version records during master-data mutations.
- Verify audit history retrieval after the recorded version.

## Overall status
Core P01 master-data APIs and basic organization isolation are implemented and manually validated. Full P01/V01 acceptance is not yet achieved because protected-document security, production authorization, and automated test coverage remain outstanding.

## Role permissions and automated tests
- Added a centralized permission matrix for six approved roles.
- Added automated permission tests: 5 passed.
- Added membership soft-revocation endpoint; revocation is not yet protected by authenticated administrator authorization.
- Result: permission-helper tests PASS; production authorization remains an acceptance gap.

## Audit log retrieval
- Organization audit-log endpoint returned two entries.
- Confirmed CREATE and UPDATE events for the supplier record.
- Record-change history retrieval endpoint returned 404 and remains an acceptance gap.
