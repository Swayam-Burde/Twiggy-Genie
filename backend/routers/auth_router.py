"""Authentication, profile, and /api/eval/token routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User
from backend.schemas import EvalTokenRequest, LoginRequest, ProfileUpdateRequest, SignupRequest
from backend.services import auth_service

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/auth/signup", status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, db: Session = Depends(get_db)) -> dict:
    try:
        user, token = auth_service.create_user_with_token(
            db,
            email=payload.email,
            password=payload.password,
            name=payload.name,
            city=payload.city,
            address=payload.address,
            lat=payload.lat,
            lng=payload.lng,
            diet=payload.diet,
            allergens=payload.allergens,
            default_budget=payload.default_budget,
            is_eval=False,
        )
        return {"token": token, "user": user}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> dict:
    try:
        user, token = auth_service.authenticate_user(db, payload.email, payload.password)
        return {"token": token, "user": user}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


@router.post("/eval/token")
def create_eval_token(payload: EvalTokenRequest, db: Session = Depends(get_db)) -> dict:
    """Required contract: create a fresh user with the given profile and return {"token": "..."}."""
    try:
        user, token = auth_service.create_user_with_token(
            db,
            name=payload.name,
            city=payload.city,
            address=payload.address,
            lat=payload.lat,
            lng=payload.lng,
            diet=payload.diet,
            allergens=payload.allergens,
            default_budget=payload.budget,
            is_eval=True,
        )
        return {"token": token, "user": user}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/me")
def get_me(user: User = Depends(auth_service.get_current_user)) -> dict:
    return {"user": auth_service.serialize_user(user)}


@router.put("/me")
def update_me(
    payload: ProfileUpdateRequest,
    user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        updated = auth_service.update_profile(db, user, payload.model_dump(exclude_unset=True))
        return {"user": updated}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
