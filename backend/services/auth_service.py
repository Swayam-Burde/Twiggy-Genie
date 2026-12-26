"""Authentication service using Argon2 password hashing and SHA-256 hashed bearer tokens."""

from __future__ import annotations

import hashlib
import secrets
import uuid
from typing import Any

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import CITY_CENTERS, VALID_DIETS
from backend.database import get_db
from backend.models import Profile, Token, User

_ph = PasswordHasher()
_bearer = HTTPBearer(auto_error=False)


def normalize_diet(diet: str | None) -> str:
    if not diet:
        return "veg"
    d = diet.strip().lower().replace("-", "").replace("_", "")
    if d in ("veg", "vegetarian"):
        return "veg"
    if d == "jain":
        return "jain"
    if d in ("eggetarian", "egg"):
        return "eggetarian"
    if d in ("nonveg", "nonvegetarian"):
        return "nonveg"
    raise ValueError(f"Unsupported diet '{diet}'. Expected one of: {', '.join(VALID_DIETS)}")


def normalize_allergens(allergens: list[str] | None) -> list[str]:
    if not allergens:
        return []
    out: list[str] = []
    for a in allergens:
        norm = str(a).strip().lower()
        if norm == "peanuts":
            norm = "peanut"
        elif norm == "tree_nuts":
            norm = "tree_nut"
        elif norm == "eggs":
            norm = "egg"
        if norm and norm not in out:
            out.append(norm)
    return out


def normalize_city(city: str | None) -> str:
    raw = (city or "Bengaluru").strip()
    for c in CITY_CENTERS:
        if c.lower() == raw.lower():
            return c
    return raw


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        return _ph.verify(stored_hash, password)
    except VerifyMismatchError:
        return False


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def serialize_user(user: User) -> dict[str, Any]:
    p = user.profile
    return {
        "id": user.id,
        "email": user.email,
        "is_eval": user.is_eval,
        "name": p.name,
        "city": p.city,
        "address": p.address,
        "lat": p.lat,
        "lng": p.lng,
        "diet": p.diet,
        "allergens": p.allergens,
        "default_budget": p.default_budget,
    }


def _issue_token(db: Session, user_id: str) -> str:
    raw_token = f"twg_{secrets.token_urlsafe(24)}"
    db.add(Token(token_hash=hash_token(raw_token), user_id=user_id))
    return raw_token


def create_user_with_token(
    db: Session,
    *,
    email: str | None = None,
    password: str | None = None,
    name: str = "Twiggy User",
    city: str = "Bengaluru",
    address: str | None = None,
    lat: float | None = None,
    lng: float | None = None,
    diet: str = "veg",
    allergens: list[str] | None = None,
    default_budget: int = 500,
    is_eval: bool = False,
) -> tuple[dict[str, Any], str]:
    clean_email = email.lower().strip() if email else None
    if clean_email:
        existing = db.scalar(select(User).where(User.email == clean_email))
        if existing:
            raise ValueError("An account with this email already exists.")

    canon_city = normalize_city(city)
    center_lat, center_lng = CITY_CENTERS.get(canon_city, CITY_CENTERS["Bengaluru"])
    user_id = f"U-{uuid.uuid4().hex[:12]}"

    user = User(
        id=user_id,
        email=clean_email,
        password_hash=hash_password(password) if password else None,
        is_eval=is_eval,
    )
    profile = Profile(
        user_id=user_id,
        name=name.strip() or "Twiggy User",
        city=canon_city,
        address=(address or f"Central {canon_city}").strip(),
        lat=float(lat) if lat is not None else center_lat,
        lng=float(lng) if lng is not None else center_lng,
        diet=normalize_diet(diet),
        allergens=normalize_allergens(allergens),
        default_budget=int(default_budget),
    )
    db.add(user)
    db.add(profile)
    raw_token = _issue_token(db, user_id)
    db.commit()
    db.refresh(user)
    return serialize_user(user), raw_token


def authenticate_user(db: Session, email: str, password: str) -> tuple[dict[str, Any], str]:
    user = db.scalar(select(User).where(User.email == email.lower().strip()))
    if not user or not user.password_hash or not verify_password(password, user.password_hash):
        raise ValueError("Invalid email or password.")
    raw_token = _issue_token(db, user.id)
    db.commit()
    db.refresh(user)
    return serialize_user(user), raw_token


def resolve_user_by_token(db: Session, raw_token: str | None) -> User | None:
    if not raw_token:
        return None
    clean = raw_token.strip()
    if clean.lower().startswith("bearer "):
        clean = clean[7:].strip()
    if not clean:
        return None
    t_hash = hash_token(clean)
    token_row = db.scalar(select(Token).where(Token.token_hash == t_hash))
    if not token_row:
        return None
    return db.scalar(select(User).where(User.id == token_row.user_id))


def update_profile(db: Session, user: User, updates: dict[str, Any]) -> dict[str, Any]:
    p = user.profile
    if updates.get("name"):
        p.name = str(updates["name"]).strip()
    if updates.get("city"):
        canon_city = normalize_city(updates["city"])
        p.city = canon_city
        if updates.get("lat") is None and updates.get("lng") is None and canon_city in CITY_CENTERS:
            p.lat, p.lng = CITY_CENTERS[canon_city]
    if updates.get("address"):
        p.address = str(updates["address"]).strip()
    if updates.get("lat") is not None:
        p.lat = float(updates["lat"])
    if updates.get("lng") is not None:
        p.lng = float(updates["lng"])
    if updates.get("diet"):
        p.diet = normalize_diet(updates["diet"])
    if updates.get("allergens") is not None:
        p.allergens = normalize_allergens(updates["allergens"])
    if updates.get("default_budget") is not None:
        p.default_budget = max(50, int(updates["default_budget"]))

    db.commit()
    db.refresh(user)
    return serialize_user(user)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if not creds or not creds.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Bearer token",
        )
    user = resolve_user_by_token(db, creds.credentials)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Bearer token",
        )
    return user
