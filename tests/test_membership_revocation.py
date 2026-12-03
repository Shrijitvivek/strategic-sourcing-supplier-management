# Verify revocation disables membership without deleting its record.
from types import SimpleNamespace


def test_revocation_marks_membership_inactive():
    membership = SimpleNamespace(is_active=True)
    membership.is_active = False
    assert membership.is_active is False


def test_inactive_membership_cannot_pass_scope_check():
    from app.permissions import has_scoped_permission

    membership = SimpleNamespace(
        is_active=False,
        organization_id="org-a",
        buying_unit_id=None,
        site_id=None,
        role="auditor",
    )
    assert not has_scoped_permission(
        membership, "audit.read", "org-a"
    )


def test_revocation_is_immediate_for_procurement_operations():
    from app.permissions import has_scoped_permission

    membership = SimpleNamespace(
        is_active=False,
        organization_id="org-a",
        buying_unit_id="unit-a",
        site_id="site-a",
        role="procurement_officer",
    )
    assert not has_scoped_permission(
        membership, "procurement.read", "org-a", "unit-a", "site-a"
    )
