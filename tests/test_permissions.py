# Verify the approved SS-OQ-01 role and permission baseline.
from app.permissions import ROLE_PERMISSIONS, has_permission


def test_all_six_approved_roles_exist():
    assert len(ROLE_PERMISSIONS) == 6


def test_auditor_cannot_modify_records():
    assert not has_permission("auditor", "procurement.update")


def test_read_only_cannot_export():
    assert not has_permission("read_only_user", "export.read")


def test_master_data_steward_can_update_master_data():
    assert has_permission("master_data_steward", "master_data.update")


def test_unknown_role_has_no_permissions():
    assert not has_permission("unknown", "procurement.read")
