# Central permission matrix for the six SS-OQ-01 approved internal roles.
# Scope restrictions must still be checked separately for every operation.

ROLE_PERMISSIONS = {
    "organization_administrator": {
        "organization.create", "organization.read", "organization.update",
        "organization.deactivate",
        "buying_unit.create", "buying_unit.read", "buying_unit.update",
        "buying_unit.deactivate",
        "site.create", "site.read", "site.update", "site.deactivate",
        "membership.create", "membership.read", "membership.update",
        "membership.deactivate",
        "master_data.create", "master_data.read", "master_data.update",
        "master_data.deactivate",
        "procurement.read", "procurement.create", "procurement.update",
        "procurement.deactivate",
        "procurement.approve",
        "audit.read", "export.read",
    },
    "procurement_manager": {
        "procurement.read", "procurement.create", "procurement.update",
        "procurement.deactivate",
        "procurement.approve",
        "master_data.read", "master_data.create", "master_data.update",
        "audit.read",
    },
    "procurement_officer": {
        "procurement.read", "procurement.create", "procurement.update",
        "master_data.read",
    },
    "master_data_steward": {
        "master_data.read", "master_data.create", "master_data.update",
        "master_data.deactivate",
    },
    "auditor": {
        "procurement.read", "master_data.read", "audit.read",
    },
    "read_only_user": {
        "procurement.read", "master_data.read",
    },
}

# Export permission is deliberately separate from ordinary read access.
def has_permission(role: str, permission: str) -> bool:
    """Return whether a recognized role grants the requested action."""
    return permission in ROLE_PERMISSIONS.get(role.lower(), set())


# Checks role permission and exact organization/BU/site membership scope.
def has_scoped_permission(membership, permission, organization_id,
                          buying_unit_id=None, site_id=None):
    if not membership or not getattr(membership, "is_active", False):
        return False
    if str(membership.organization_id) != str(organization_id):
        return False
    if not has_permission(membership.role, permission):
        return False

    unit = membership.buying_unit_id
    site = membership.site_id

    if unit is None and site is None:
        return True
    if site is not None:
        return (site_id is not None and str(site) == str(site_id)
                and (buying_unit_id is None or str(unit) == str(buying_unit_id)))
    return buying_unit_id is not None and str(unit) == str(buying_unit_id)
