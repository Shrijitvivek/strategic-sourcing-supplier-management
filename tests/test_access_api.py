# Exercise the actual access-check and membership-revocation functions.
from types import SimpleNamespace
from uuid import uuid4
from app.access_api import check_access, revoke_membership


class Results:
    def __init__(self, records):
        self.records = records

    def all(self):
        return self.records


class FakeDB:
    def __init__(self, membership):
        self.membership = membership
        self.committed = False

    def scalar(self, query):
        return self.membership

    def scalars(self, query):
        return Results([self.membership])

    def commit(self):
        self.committed = True

    def add_all(self, records):
        self.added = records


def make_member(org, unit=None, role="procurement_officer"):
    return SimpleNamespace(
        id=uuid4(), user_id="target-user", organization_id=org, buying_unit_id=unit,
        site_id=None, role=role, is_active=True, version=1
    )


def test_access_api_allows_matching_buying_unit():
    org, unit = uuid4(), uuid4()
    member = make_member(org, role="organization_administrator")
    result = check_access(
        org, "procurement.read", unit, None, FakeDB(member),
        {"user_id": "user-a"}
    )
    assert result == {"allowed": True}


def test_access_api_denies_different_buying_unit():
    org, unit_a, unit_b = uuid4(), uuid4(), uuid4()
    member = make_member(org, unit_a, role="procurement_officer")
    result = check_access(
        org, "procurement.read", unit_b, None, FakeDB(member),
        {"user_id": "user-a"}
    )
    assert result == {"allowed": False}


def test_access_api_denies_write_for_auditor():
    org = uuid4()
    member = make_member(org, role="auditor")
    result = check_access(
        org, "procurement.update", None, None, FakeDB(member),
        {"user_id": "user-a"}
    )
    assert result == {"allowed": False}


def test_revocation_endpoint_deactivates_membership():
    org = uuid4()
    member = make_member(org, role="organization_administrator")
    result = revoke_membership(
        org, member.id, FakeDB(member), {"user_id": "admin"}
    )
    assert member.is_active is False
    assert result["status"] == "revoked"
