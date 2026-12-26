"""Commerce API routes: restaurants, menus, carts, preview/place/track/cancel orders."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User
from backend.schemas import (
    AddToCartRequest,
    PlaceOrderRequest,
    PreviewOrderRequest,
    UpdateCartItemRequest,
)
from backend.services import auth_service, commerce_service
from backend.services.guardrails_service import GuardrailViolation

router = APIRouter(prefix="/api", tags=["commerce"])


@router.get("/restaurants")
def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    diet: str | None = None,
    max_price: int | None = Query(default=None, ge=1),
    min_rating: float | None = Query(default=None, ge=0, le=5),
    max_eta_minutes: int | None = Query(default=None, ge=1),
    min_spice: int | None = Query(default=None, ge=1, le=5),
    max_spice: int | None = Query(default=None, ge=1, le=5),
    query: str | None = None,
    open_only: bool = True,
    limit: int = Query(default=10, ge=1, le=50),
    user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return commerce_service.search_restaurants(
        db,
        user,
        city=city,
        cuisine=cuisine,
        diet=diet,
        max_price=max_price,
        min_rating=min_rating,
        max_eta_minutes=max_eta_minutes,
        min_spice=min_spice,
        max_spice=max_spice,
        query=query,
        open_only=open_only,
        limit=limit,
    )


@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    max_price: int | None = Query(default=None, ge=1),
    min_spice: int | None = Query(default=None, ge=1, le=5),
    max_spice: int | None = Query(default=None, ge=1, le=5),
    max_eta_minutes: int | None = Query(default=None, ge=1),
    query: str | None = None,
    user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        return commerce_service.get_menu(
            db,
            user,
            restaurant_id,
            max_price=max_price,
            min_spice=min_spice,
            max_spice=max_spice,
            max_eta_minutes=max_eta_minutes,
            query=query,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/cart")
def get_cart(
    user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return commerce_service.view_cart(db, user)


@router.post("/cart/items")
def add_cart_item(
    payload: AddToCartRequest,
    user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        return commerce_service.add_to_cart(
            db,
            user,
            payload.dish_id,
            quantity=payload.quantity,
            replace_cart_if_different_restaurant=payload.replace_cart_if_different_restaurant,
        )
    except GuardrailViolation as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error_code": exc.code, "message": exc.message, "details": exc.details},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.put("/cart/items/{dish_id}")
def update_cart_item(
    dish_id: str,
    payload: UpdateCartItemRequest,
    user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        return commerce_service.set_cart_quantity(db, user, dish_id, payload.quantity)
    except GuardrailViolation as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error_code": exc.code, "message": exc.message, "details": exc.details},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete("/cart/items/{dish_id}")
def delete_cart_item(
    dish_id: str,
    user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return commerce_service.remove_from_cart(db, user, dish_id)


@router.post("/cart/clear")
def clear_cart(
    user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return commerce_service.clear_cart(db, user)


@router.post("/orders/preview")
def preview_order(
    payload: PreviewOrderRequest,
    user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        return commerce_service.preview_order(db, user, delivery_address=payload.delivery_address)
    except GuardrailViolation as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error_code": exc.code, "message": exc.message, "details": exc.details},
        ) from exc


@router.post("/orders", status_code=status.HTTP_201_CREATED)
def place_order(
    payload: PlaceOrderRequest,
    user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        return commerce_service.place_order(
            db,
            user,
            payload.confirmation_id,
            confirm_high_value=payload.confirm_high_value,
        )
    except GuardrailViolation as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error_code": exc.code, "message": exc.message, "details": exc.details},
        ) from exc


@router.get("/orders")
def list_orders(
    user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return {"orders": commerce_service.list_orders(db, user)}


@router.get("/orders/{order_id}")
def track_order(
    order_id: str,
    user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        return commerce_service.track_order(db, user, order_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/orders/{order_id}/cancel")
def cancel_order(
    order_id: str,
    user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        return commerce_service.cancel_order(db, user, order_id)
    except GuardrailViolation as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error_code": exc.code, "message": exc.message, "details": exc.details},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
