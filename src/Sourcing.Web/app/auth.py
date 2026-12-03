import os
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from .permissions import has_scoped_permission
from .models import Membership

bearer = HTTPBearer(auto_error=False)

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
):
    secret = os.getenv("JWT_SECRET")
    if not secret:
        raise HTTPException(503, "Authentication is not configured")
    if not credentials:
        raise HTTPException(401, "Bearer token required")

    try:
        claims = jwt.decode(
            credentials.credentials,
            secret,
            algorithms=["HS256"],
            options={"require": ["sub", "exp"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid or expired token")

    return {"user_id": claims["sub"]}


def get_active_memberships(db: Session, user_id: str, organization_id):
    return db.scalars(select(Membership).where(
        Membership.user_id == user_id,
        Membership.organization_id == organization_id,
        Membership.is_active.is_(True),
    )).all()


def require_membership(
    db: Session,
    user: dict,
    organization_id,
    permission: str,
    buying_unit_id=None,
    site_id=None,
):
    for membership in get_active_memberships(db, user["user_id"], organization_id):
        if has_scoped_permission(
            membership, permission, organization_id,
            buying_unit_id, site_id
        ):
            return membership
    raise HTTPException(403, "Permission denied")
