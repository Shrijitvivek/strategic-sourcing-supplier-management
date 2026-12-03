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
        "audit.read", "export.read",
    },
    "procurement_manager": {
        "procurement.read", "procurement.create", "procurement.update",
        "procurement.deactivate",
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
