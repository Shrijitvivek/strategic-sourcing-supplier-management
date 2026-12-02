from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import get_db
from .models import UnitOfMeasure, Currency

router = APIRouter(prefix="/api/v1/reference-data", tags=["Reference Data"])


@router.get("/units-of-measure")
def list_units(db: Session = Depends(get_db)):
    records = db.scalars(
        select(UnitOfMeasure)
        .where(UnitOfMeasure.is_active.is_(True))
        .order_by(UnitOfMeasure.code)
    ).all()

    return [
        {"code": x.code, "name": x.name, "version": x.version,
         "is_active": x.is_active}
        for x in records
    ]


@router.get("/units-of-measure/{code}")
def get_unit(code: str, db: Session = Depends(get_db)):
    item = db.get(UnitOfMeasure, code.upper())

    if item is None or not item.is_active:
        raise HTTPException(404, "Active unit not found")

    return {
        "code": item.code,
        "name": item.name,
        "version": item.version,
        "is_active": item.is_active,
    }


@router.get("/currencies")
def list_currencies(db: Session = Depends(get_db)):
    records = db.scalars(
        select(Currency)
        .where(Currency.is_active.is_(True))
        .order_by(Currency.code)
    ).all()

    return [
        {"code": x.code, "name": x.name, "version": x.version,
         "is_active": x.is_active}
        for x in records
    ]


@router.get("/currencies/{code}")
def get_currency(code: str, db: Session = Depends(get_db)):
    item = db.get(Currency, code.upper())

    if item is None or not item.is_active:
        raise HTTPException(404, "Active currency not found")

    return {
        "code": item.code,
        "name": item.name,
        "version": item.version,
        "is_active": item.is_active,
    }


from pydantic import BaseModel, Field


class ReferenceUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


def update_reference(db, model, code, name):
    item = db.get(model, code.upper())
    if item is None:
        raise HTTPException(404, "Reference record not found")

    item.name = name
    item.version += 1
    db.commit()
    db.refresh(item)

    return {
        "code": item.code,
        "name": item.name,
        "version": item.version,
        "is_active": item.is_active,
    }


def deactivate_reference(db, model, code):
    item = db.get(model, code.upper())
    if item is None:
        raise HTTPException(404, "Reference record not found")

    if item.is_active:
        item.is_active = False
        item.version += 1
        db.commit()
        db.refresh(item)

    return {
        "code": item.code,
        "name": item.name,
        "version": item.version,
        "is_active": item.is_active,
    }


@router.put("/units-of-measure/{code}")
def update_unit(code: str, payload: ReferenceUpdate, db: Session = Depends(get_db)):
    return update_reference(db, UnitOfMeasure, code, payload.name)


@router.put("/currencies/{code}")
def update_currency(code: str, payload: ReferenceUpdate, db: Session = Depends(get_db)):
    return update_reference(db, Currency, code, payload.name)


@router.post("/units-of-measure/{code}/deactivate")
def deactivate_unit(code: str, db: Session = Depends(get_db)):
    return deactivate_reference(db, UnitOfMeasure, code)


@router.post("/currencies/{code}/deactivate")
def deactivate_currency(code: str, db: Session = Depends(get_db)):
    return deactivate_reference(db, Currency, code)
