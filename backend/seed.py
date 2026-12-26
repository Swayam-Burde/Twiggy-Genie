"""Idempotent seed script for Twiggy Genie (120 restaurants, 3,000 dishes)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.database import Base, SessionLocal, engine
from backend.models import Dish, Restaurant

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("TWIGGY_DATA_DIR", BASE_DIR / "twiggy_genie_v1"))


def seed_database(db: Session, data_dir: Path | None = None) -> tuple[int, int]:
    """Seed restaurants and dishes if tables are empty. Returns (restaurants_count, dishes_count)."""
    src_dir = data_dir or DATA_DIR
    existing_rest = db.scalar(select(func.count()).select_from(Restaurant)) or 0
    existing_dish = db.scalar(select(func.count()).select_from(Dish)) or 0
    if existing_rest > 0 and existing_dish > 0:
        return existing_rest, existing_dish

    with open(src_dir / "restaurants.json", "r", encoding="utf-8") as f:
        restaurants_raw = json.load(f)
    with open(src_dir / "dishes.json", "r", encoding="utf-8") as f:
        dishes_raw = json.load(f)

    if existing_rest == 0:
        db.add_all(
            [
                Restaurant(
                    id=r["id"],
                    name=r["name"],
                    city=r["city"],
                    cuisine=r["cuisine"],
                    description=r["description"],
                    lat=float(r["lat"]),
                    lng=float(r["lng"]),
                    rating=float(r["rating"]),
                    open_hours=r["open_hours"],
                    is_open=bool(r["is_open"]),
                    price_band=int(r["price_band"]),
                )
                for r in restaurants_raw
            ]
        )
        db.flush()

    if existing_dish == 0:
        db.add_all(
            [
                Dish(
                    id=d["id"],
                    restaurant_id=d["restaurant_id"],
                    name=d["name"],
                    veg_type=d["veg_type"],
                    jain_friendly=bool(d["jain_friendly"]),
                    spice_level=int(d["spice_level"]),
                    allergens=list(d.get("allergens", [])),
                    price=int(d["price"]),
                    prep_minutes=int(d["prep_minutes"]),
                    rating=float(d["rating"]),
                )
                for d in dishes_raw
            ]
        )

    db.commit()
    return (
        db.scalar(select(func.count()).select_from(Restaurant)) or 0,
        db.scalar(select(func.count()).select_from(Dish)) or 0,
    )


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        r_count, d_count = seed_database(session)
        print(f"Seed complete: {r_count} restaurants, {d_count} dishes.")
