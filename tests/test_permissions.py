# Tests for SS-OQ-01 role permissions and organization/BU/site scope.
from types import SimpleNamespace
from app.permissions import (
    ROLE_PERMISSIONS, has_permission, has_scoped_permission
)

ORG = "org-a"
UNIT_A = "unit-a"
UNIT_B = "unit-b"
SITE_A = "site-a"


def member(role, unit=None, site=None, active=True, org=ORG):
    return SimpleNamespace(
        role=role, organization_id=org,
        buying_unit_id=unit, site_id=site, is_active=active
    )


def test_six_approved_roles_exist():
    assert len(ROLE_PERMISSIONS) == 6


def test_admin_can_manage_memberships():
    assert has_permission("organization_administrator", "membership.create")


def test_manager_can_update_procurement():
    assert has_permission("procurement_manager", "procurement.update")


def test_officer_cannot_deactivate_procurement():
    assert not has_permission("procurement_officer", "procurement.deactivate")


def test_steward_can_update_master_data():
    assert has_permission("master_data_steward", "master_data.update")


def test_auditor_is_read_only_and_can_read_audit():
    assert has_permission("auditor", "audit.read")
    assert not has_permission("auditor", "master_data.update")


def test_read_only_cannot_export():
    assert not has_permission("read_only_user", "export.read")


def test_unknown_role_denied():
    assert not has_permission("unknown", "procurement.read")


def test_buying_unit_scope():
    m = member("procurement_officer", unit=UNIT_A)
    assert has_scoped_permission(m, "procurement.read", ORG, UNIT_A)
    assert not has_scoped_permission(m, "procurement.read", ORG, UNIT_B)


def test_site_scope():
    m = member("procurement_officer", unit=UNIT_A, site=SITE_A)
    assert has_scoped_permission(m, "procurement.read", ORG, UNIT_A, SITE_A)
    assert not has_scoped_permission(m, "procurement.read", ORG, UNIT_A, "site-b")


def test_inactive_and_foreign_memberships_denied():
    assert not has_scoped_permission(
        member("auditor", active=False), "audit.read", ORG
    )
    assert not has_scoped_permission(
        member("auditor", org="org-b"), "audit.read", ORG
    )


def test_site_membership_rejects_wrong_buying_unit():
    m = member("procurement_officer", unit=UNIT_A, site=SITE_A)
    assert not has_scoped_permission(m, "procurement.read", ORG, UNIT_B, SITE_A)


def test_cross_organization_scope_manipulation_denied():
    m = member("organization_administrator", org="org-b")
    assert not has_scoped_permission(
        m, "membership.create", ORG, UNIT_A, SITE_A
    )
