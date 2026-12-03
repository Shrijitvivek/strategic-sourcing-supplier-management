import os
import uuid
import re
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import get_current_user
from .database import get_db
from .models import (
    Membership, Supplier, SupplierScopeStatus,
    QualificationEvidence, AuditLog, Site
)
from .permissions import has_scoped_permission

router = APIRouter(prefix="/api/v1", tags=["Supplier Documents"])

STORAGE = Path(os.getenv(
    "PRIVATE_DOCUMENT_DIR", "var/private_supplier_documents"
)).resolve()
MAX_SIZE = 10 * 1024 * 1024
ALLOWED_PERMISSIONS = {"procurement.read", "procurement.create"}
ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".doc", ".docx", ".txt"}
ALLOWED_MIME_TYPES = {
    "application/pdf", "image/png", "image/jpeg",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
}


def authorize(db, user_id, supplier, scope, permission):
    site = db.get(Site, scope.site_id)
    if not site:
        return None
    memberships = db.scalars(select(Membership).where(
        Membership.user_id == user_id,
        Membership.organization_id == supplier.organization_id,
        Membership.is_active.is_(True),
    )).all()

    return next((
        member for member in memberships
        if has_scoped_permission(
            member, permission, supplier.organization_id,
            site.buying_unit_id, scope.site_id
        )
    ), None)


def audit(db, user_id, role, supplier, scope, action, entity_id, details):
    db.add(AuditLog(
        actor_id=user_id,
        actor_role=role,
        organization_id=supplier.organization_id,
        scope_type="site",
        scope_id=scope.site_id,
        action=action,
        entity_type="qualification_evidence",
        entity_id=entity_id,
        entity_version=1,
        reason="Supplier document access",
        details=details,
    ))
    db.commit()


def get_authenticated_role(db, user_id, supplier):
    memberships = db.scalars(select(Membership).where(
        Membership.user_id == user_id,
        Membership.organization_id == supplier.organization_id,
        Membership.is_active.is_(True),
    )).all()
    return memberships[0].role if memberships else "unknown"


@router.post("/suppliers/{supplier_id}/scopes/{scope_id}/documents")
async def upload_document(
    supplier_id: UUID,
    scope_id: UUID,
    file: UploadFile = File(...),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    supplier = db.get(Supplier, supplier_id)
    scope = db.get(SupplierScopeStatus, scope_id)

    if not supplier or not supplier.is_active or not scope or scope.supplier_id != supplier_id:
        raise HTTPException(404, "Supplier scope not found")

    member = authorize(db, user["user_id"], supplier, scope, "procurement.create")
    if not member:
        audit(db, user["user_id"], get_authenticated_role(db, user["user_id"], supplier),
              supplier, scope, "document.upload_denied", scope_id,
              {"filename": Path(file.filename or "").name})
        raise HTTPException(403, "Document upload not permitted")

    content = await file.read(MAX_SIZE + 1)
    if not content or len(content) > MAX_SIZE:
        raise HTTPException(413, "File must be between 1 byte and 10 MB")
    filename = Path(file.filename or "").name
    if not filename or filename in {".", ".."} or re.search(r"[\x00-\x1f\x7f]", filename):
        raise HTTPException(400, "Invalid filename")
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(415, "Unsupported file type")
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(415, "Unsupported content type")

    document_id = uuid.uuid4()
    STORAGE.mkdir(parents=True, exist_ok=True)
    stored_name = f"{document_id}.private"
    destination = STORAGE / stored_name
    destination.write_bytes(content)

    evidence = QualificationEvidence(
        id=document_id,
        supplier_id=supplier_id,
        supplier_scope_status_id=scope_id,
        file_reference=stored_name,
    )
    db.add(evidence)
    try:
        db.flush()
        audit(db, user["user_id"], member.role, supplier, scope,
              "document.uploaded", document_id, {"filename": filename})
    except Exception:
        db.rollback()
        destination.unlink(missing_ok=True)
        raise

    return {"document_id": str(document_id), "status": "uploaded"}


@router.get("/suppliers/{supplier_id}/scopes/{scope_id}/documents/{document_id}")
def download_document(
    supplier_id: UUID,
    scope_id: UUID,
    document_id: UUID,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    supplier = db.get(Supplier, supplier_id)
    scope = db.get(SupplierScopeStatus, scope_id)

    if not supplier or not supplier.is_active or not scope or scope.supplier_id != supplier_id:
        raise HTTPException(404, "Supplier scope not found")

    member = authorize(db, user["user_id"], supplier, scope, "procurement.read")
    if not member:
        audit(db, user["user_id"], "unknown", supplier, scope,
              "document.access_denied", scope_id, {
                  "document_id": str(document_id),
                  "actor_role": get_authenticated_role(db, user["user_id"], supplier),
              })
        raise HTTPException(403, "Document access not permitted")

    evidence = db.scalar(select(QualificationEvidence).where(
        QualificationEvidence.id == document_id,
        QualificationEvidence.supplier_id == supplier_id,
        QualificationEvidence.supplier_scope_status_id == scope_id,
    ))
    if not evidence:
        raise HTTPException(404, "Document not found")

    path = (STORAGE / evidence.file_reference).resolve()
    if path.parent != STORAGE or not path.is_file():
        raise HTTPException(404, "Private document file not found")

    audit(db, user["user_id"], member.role, supplier, scope,
          "document.downloaded", document_id, {})
    return FileResponse(path, filename=str(document_id))
