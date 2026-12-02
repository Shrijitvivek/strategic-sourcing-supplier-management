import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "src/Sourcing.Web")
)

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Currency, UnitOfMeasure


UNITS = [
    ("EA", "Each"),
    ("KG", "Kilogram"),
    ("G", "Gram"),
    ("L", "Litre"),
    ("M", "Metre"),
    ("HOUR", "Hour"),
]

CURRENCIES = [
    ("INR", "Indian Rupee"),
    ("USD", "US Dollar"),
]


def seed():
    with SessionLocal() as db:
        added_units = 0
        added_currencies = 0

        for code, name in UNITS:
            if db.get(UnitOfMeasure, code) is None:
                db.add(UnitOfMeasure(code=code, name=name))
                added_units += 1

        for code, name in CURRENCIES:
            if db.get(Currency, code) is None:
                db.add(Currency(code=code, name=name))
                added_currencies += 1

        db.commit()

        print(f"Units added: {added_units}")
        print(f"Currencies added: {added_currencies}")
        print("Reference data seeding completed.")


if __name__ == "__main__":
    seed()
