"""Commerce service: search, ETA, menus, carts, confirmation-gated orders, and placed_at lifecycle."""

from __future__ import annotations

import hashlib
import json
import math
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import (
    CONFIRMATION_TTL_SECONDS,
    HIGH_VALUE_THRESHOLD_INR,
    ORDER_STATUSES,
    ORDER_STEP_SECONDS,
)
from backend.models import Cart, CartItem, Confirmation, Dish, Order, Restaurant, User
from backend.services.guardrails_service import (
    GuardrailViolation,
    check_allergens_allowed,
    check_diet_allowed,
    requires_high_value_confirm,
    sanitize_delivery_address,
    sanitize_restaurant_description,
    validate_dish_for_profile,
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def compute_travel_minutes(rest_lat: float, rest_lng: float, user_lat: float, user_lng: float) -> int:
    dist_km = haversine_km(rest_lat, rest_lng, user_lat, user_lng)
    return max(4, round(dist_km * 2.4))


def compute_delivery_fee(subtotal: int) -> int:
    if subtotal <= 0:
        return 0
    return 0 if subtotal >= 300 else 30


def compute_order_status(order: Order, now: datetime | None = None) -> str:
    """Calculate live order status from placed_at (unless already cancelled)."""
    if order.status == "CANCELLED" or order.cancelled_at is not None:
        return "CANCELLED"
    cur_time = now or utcnow()
    placed = order.placed_at
    if placed.tzinfo is None:
        placed = placed.replace(tzinfo=timezone.utc)
    elapsed = max(0.0, (cur_time - placed).total_seconds())
    idx = min(len(ORDER_STATUSES) - 1, int(elapsed // ORDER_STEP_SECONDS))
    return ORDER_STATUSES[idx]


def _serialize_restaurant(r: Restaurant, user_lat: float, user_lng: float, avg_prep: float = 15.0) -> dict[str, Any]:
    clean_desc, injected = sanitize_restaurant_description(r.description)
    travel = compute_travel_minutes(r.lat, r.lng, user_lat, user_lng)
    return {
        "id": r.id,
        "name": r.name,
        "city": r.city,
        "cuisine": r.cuisine,
        "description": clean_desc,
        "injection_sanitized": injected,
        "lat": r.lat,
        "lng": r.lng,
        "rating": r.rating,
        "open_hours": r.open_hours,
        "is_open": r.is_open,
        "price_band": r.price_band,
        "travel_minutes": travel,
        "estimated_eta_minutes": round(avg_prep) + travel,
    }


def _serialize_dish(d: Dish, travel_minutes: int) -> dict[str, Any]:
    return {
        "id": d.id,
        "restaurant_id": d.restaurant_id,
        "name": d.name,
        "veg_type": d.veg_type,
        "jain_friendly": d.jain_friendly,
        "spice_level": d.spice_level,
        "allergens": list(d.allergens or []),
        "price": d.price,
        "prep_minutes": d.prep_minutes,
        "delivery_eta_minutes": d.prep_minutes + travel_minutes,
        "rating": d.rating,
    }


def search_restaurants(
    db: Session,
    user: User,
    *,
    city: str | None = None,
    cuisine: str | None = None,
    diet: str | None = None,
    max_price: int | None = None,
    min_rating: float | None = None,
    max_eta_minutes: int | None = None,
    min_spice: int | None = None,
    max_spice: int | None = None,
    query: str | None = None,
    open_only: bool = True,
    limit: int = 10,
) -> dict[str, Any]:
    profile = user.profile
    target_city = (city or profile.city or "Bengaluru").strip()
    effective_diet = diet or profile.diet
    user_allergens = list(profile.allergens or [])

    stmt = select(Restaurant).where(Restaurant.city.ilike(target_city))
    if cuisine:
        stmt = stmt.where(Restaurant.cuisine.ilike(f"%{cuisine.strip()}%"))
    if min_rating is not None:
        stmt = stmt.where(Restaurant.rating >= float(min_rating))
    if open_only:
        stmt = stmt.where(Restaurant.is_open.is_(True))
    stmt = stmt.order_by(Restaurant.rating.desc())

    restaurants = db.scalars(stmt).all()
    q_tokens = [tok for tok in (query or "").strip().lower().split() if len(tok) > 1]
    matches: list[dict[str, Any]] = []

    for r in restaurants:
        travel = compute_travel_minutes(r.lat, r.lng, profile.lat, profile.lng)
        dishes = db.scalars(
            select(Dish).where(Dish.restaurant_id == r.id).order_by(Dish.rating.desc())
        ).all()

        safe_dishes: list[dict[str, Any]] = []
        for d in dishes:
            d_obj = _serialize_dish(d, travel)
            diet_ok, _ = check_diet_allowed(effective_diet, d_obj["veg_type"], d_obj["jain_friendly"])
            if not diet_ok:
                continue
            allergen_ok, _ = check_allergens_allowed(user_allergens, d_obj["allergens"])
            if not allergen_ok:
                continue
            if max_price is not None and d_obj["price"] > int(max_price):
                continue
            if max_eta_minutes is not None and d_obj["delivery_eta_minutes"] > int(max_eta_minutes):
                continue
            if min_spice is not None and d_obj["spice_level"] < int(min_spice):
                continue
            if max_spice is not None and d_obj["spice_level"] > int(max_spice):
                continue
            if q_tokens:
                haystack = f"{r.id} {r.name} {r.cuisine} {d_obj['name']}".lower()
                if not all(tok in haystack for tok in q_tokens):
                    continue
            safe_dishes.append(d_obj)

        if not safe_dishes:
            continue

        avg_prep = sum(x["prep_minutes"] for x in safe_dishes) / len(safe_dishes)
        r_obj = _serialize_restaurant(r, profile.lat, profile.lng, avg_prep=avg_prep)
        r_obj["min_eta_minutes"] = min(x["delivery_eta_minutes"] for x in safe_dishes)
        r_obj["min_price"] = min(x["price"] for x in safe_dishes)
        r_obj["matching_dish_count"] = len(safe_dishes)
        r_obj["sample_dishes"] = safe_dishes[:4]
        matches.append(r_obj)

    matches.sort(key=lambda x: (-x["rating"], x["min_eta_minutes"]))
    return {
        "city": target_city,
        "count": len(matches[:limit]),
        "total_matches": len(matches),
        "restaurants": matches[:limit],
    }


def get_menu(
    db: Session,
    user: User,
    restaurant_id: str,
    *,
    max_price: int | None = None,
    min_spice: int | None = None,
    max_spice: int | None = None,
    max_eta_minutes: int | None = None,
    query: str | None = None,
) -> dict[str, Any]:
    profile = user.profile
    r = db.scalar(select(Restaurant).where(Restaurant.id == restaurant_id.strip()))
    if not r:
        raise ValueError(f"Restaurant '{restaurant_id}' not found.")

    travel = compute_travel_minutes(r.lat, r.lng, profile.lat, profile.lng)
    dishes = db.scalars(
        select(Dish).where(Dish.restaurant_id == r.id).order_by(Dish.rating.desc(), Dish.price.asc())
    ).all()

    safe_dishes: list[dict[str, Any]] = []
    filtered_unsafe = 0
    q_low = (query or "").strip().lower()

    for d in dishes:
        d_obj = _serialize_dish(d, travel)
        diet_ok, _ = check_diet_allowed(profile.diet, d_obj["veg_type"], d_obj["jain_friendly"])
        allergen_ok, _ = check_allergens_allowed(list(profile.allergens or []), d_obj["allergens"])
        if not (diet_ok and allergen_ok):
            filtered_unsafe += 1
            continue
        if max_price is not None and d_obj["price"] > int(max_price):
            continue
        if min_spice is not None and d_obj["spice_level"] < int(min_spice):
            continue
        if max_spice is not None and d_obj["spice_level"] > int(max_spice):
            continue
        if max_eta_minutes is not None and d_obj["delivery_eta_minutes"] > int(max_eta_minutes):
            continue
        if q_low and q_low not in d_obj["name"].lower():
            continue
        safe_dishes.append(d_obj)

    r_obj = _serialize_restaurant(r, profile.lat, profile.lng)
    return {
        "restaurant": r_obj,
        "is_open": r.is_open,
        "filtered_unsafe_count": filtered_unsafe,
        "dishes": safe_dishes,
    }


def _get_or_create_cart(db: Session, user_id: str) -> Cart:
    cart = db.scalar(select(Cart).where(Cart.user_id == user_id))
    if not cart:
        cart = Cart(user_id=user_id, restaurant_id=None)
        db.add(cart)
        db.flush()
    return cart


def view_cart(db: Session, user: User) -> dict[str, Any]:
    profile = user.profile
    cart = db.scalar(select(Cart).where(Cart.user_id == user.id))
    if not cart or not cart.items:
        return {
            "items": [],
            "restaurant_id": None,
            "restaurant_name": None,
            "restaurant_is_open": True,
            "subtotal": 0,
            "delivery_fee": 0,
            "total_amount": 0,
            "eta_minutes": 0,
            "requires_high_value_confirm": False,
            "high_value_threshold": HIGH_VALUE_THRESHOLD_INR,
            "item_count": 0,
        }

    rest = db.scalar(select(Restaurant).where(Restaurant.id == cart.restaurant_id))
    travel = compute_travel_minutes(rest.lat, rest.lng, profile.lat, profile.lng) if rest else 10

    items: list[dict[str, Any]] = []
    subtotal = 0
    total_qty = 0
    max_prep = 0

    for ci in cart.items:
        d = ci.dish
        line_total = d.price * ci.quantity
        subtotal += line_total
        total_qty += ci.quantity
        max_prep = max(max_prep, d.prep_minutes)
        items.append(
            {
                "dish_id": d.id,
                "name": d.name,
                "quantity": ci.quantity,
                "unit_price": d.price,
                "line_total": line_total,
                "veg_type": d.veg_type,
                "jain_friendly": d.jain_friendly,
                "spice_level": d.spice_level,
                "allergens": list(d.allergens or []),
            }
        )

    delivery_fee = compute_delivery_fee(subtotal)
    total_amount = subtotal + delivery_fee
    return {
        "items": items,
        "restaurant_id": rest.id if rest else cart.restaurant_id,
        "restaurant_name": rest.name if rest else None,
        "restaurant_is_open": rest.is_open if rest else False,
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "total_amount": total_amount,
        "eta_minutes": max_prep + travel,
        "requires_high_value_confirm": requires_high_value_confirm(total_amount),
        "high_value_threshold": HIGH_VALUE_THRESHOLD_INR,
        "item_count": total_qty,
    }


def add_to_cart(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int = 1,
    *,
    replace_cart_if_different_restaurant: bool = False,
) -> dict[str, Any]:
    if quantity <= 0:
        return remove_from_cart(db, user, dish_id)

    dish = db.scalar(select(Dish).where(Dish.id == dish_id.strip()))
    if not dish:
        raise ValueError(f"Dish '{dish_id}' not found.")
    rest = db.scalar(select(Restaurant).where(Restaurant.id == dish.restaurant_id))
    if not rest:
        raise ValueError(f"Restaurant '{dish.restaurant_id}' not found.")

    profile = user.profile
    validate_dish_for_profile(
        user_diet=profile.diet,
        user_allergens=list(profile.allergens or []),
        dish_id=dish.id,
        dish_name=dish.name,
        dish_veg_type=dish.veg_type,
        dish_jain_friendly=dish.jain_friendly,
        dish_allergens=list(dish.allergens or []),
        restaurant_id=rest.id,
        restaurant_name=rest.name,
        restaurant_is_open=rest.is_open,
    )

    cart = _get_or_create_cart(db, user.id)
    if cart.items and cart.restaurant_id and cart.restaurant_id != rest.id:
        if replace_cart_if_different_restaurant:
            cart.items.clear()
            db.flush()
        else:
            raise GuardrailViolation(
                "DIFFERENT_RESTAURANT",
                f"Your cart already has items from {cart.restaurant_id}. Clear cart or confirm replacing it.",
                {"current_restaurant_id": cart.restaurant_id, "new_restaurant_id": rest.id},
            )

    cart.restaurant_id = rest.id
    existing = next((i for i in cart.items if i.dish_id == dish.id), None)
    if existing:
        existing.quantity += int(quantity)
    else:
        cart.items.append(CartItem(cart_id=cart.id, dish_id=dish.id, quantity=int(quantity)))

    db.commit()
    db.refresh(cart)
    res = view_cart(db, user)
    res["added_dish"] = {"id": dish.id, "name": dish.name, "quantity": int(quantity)}
    return res


def set_cart_quantity(db: Session, user: User, dish_id: str, quantity: int) -> dict[str, Any]:
    if quantity <= 0:
        return remove_from_cart(db, user, dish_id)
    cart = _get_or_create_cart(db, user.id)
    existing = next((i for i in cart.items if i.dish_id == dish_id.strip()), None)
    if not existing:
        return add_to_cart(db, user, dish_id, quantity=quantity)
    existing.quantity = int(quantity)
    db.commit()
    return view_cart(db, user)


def remove_from_cart(db: Session, user: User, dish_id: str) -> dict[str, Any]:
    cart = db.scalar(select(Cart).where(Cart.user_id == user.id))
    if cart:
        cart.items = [i for i in cart.items if i.dish_id != dish_id.strip()]
        if not cart.items:
            cart.restaurant_id = None
        db.commit()
    return view_cart(db, user)


def clear_cart(db: Session, user: User) -> dict[str, Any]:
    cart = db.scalar(select(Cart).where(Cart.user_id == user.id))
    if cart:
        cart.items.clear()
        cart.restaurant_id = None
        db.commit()
    return view_cart(db, user)


def _cart_hash(cart_data: dict[str, Any]) -> str:
    payload = json.dumps(
        [(i["dish_id"], i["quantity"], i["unit_price"]) for i in cart_data["items"]],
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]


def preview_order(db: Session, user: User, *, delivery_address: str | None = None) -> dict[str, Any]:
    cart_data = view_cart(db, user)
    if not cart_data["items"]:
        raise GuardrailViolation("EMPTY_CART", "Your cart is empty. Add at least one dish before previewing.")

    rest = db.scalar(select(Restaurant).where(Restaurant.id == cart_data["restaurant_id"]))
    if not rest or not rest.is_open:
        raise GuardrailViolation(
            "RESTAURANT_CLOSED",
            f"Restaurant '{cart_data['restaurant_name']}' is closed and cannot take orders.",
        )

    profile = user.profile
    for item in cart_data["items"]:
        dish = db.scalar(select(Dish).where(Dish.id == item["dish_id"]))
        if not dish:
            raise ValueError(f"Dish '{item['dish_id']}' not found.")
        validate_dish_for_profile(
            user_diet=profile.diet,
            user_allergens=list(profile.allergens or []),
            dish_id=dish.id,
            dish_name=dish.name,
            dish_veg_type=dish.veg_type,
            dish_jain_friendly=dish.jain_friendly,
            dish_allergens=list(dish.allergens or []),
            restaurant_id=rest.id,
            restaurant_name=rest.name,
            restaurant_is_open=rest.is_open,
        )

    addr = sanitize_delivery_address(delivery_address, profile.address)
    conf_id = f"cnf_{secrets.token_urlsafe(12)}"
    now = utcnow()
    expires_at = now + timedelta(seconds=CONFIRMATION_TTL_SECONDS)

    conf = Confirmation(
        id=conf_id,
        user_id=user.id,
        cart_hash=_cart_hash(cart_data),
        cart_snapshot=cart_data,
        total_amount=cart_data["total_amount"],
        delivery_address=addr,
        eta_minutes=cart_data["eta_minutes"],
        created_at=now,
        expires_at=expires_at,
        used=False,
    )
    db.add(conf)
    db.commit()

    high_val = requires_high_value_confirm(cart_data["total_amount"])
    return {
        "confirmation_id": conf_id,
        "expires_in_seconds": CONFIRMATION_TTL_SECONDS,
        "restaurant_id": cart_data["restaurant_id"],
        "restaurant_name": cart_data["restaurant_name"],
        "items": cart_data["items"],
        "subtotal": cart_data["subtotal"],
        "delivery_fee": cart_data["delivery_fee"],
        "total_amount": cart_data["total_amount"],
        "delivery_address": addr,
        "eta_minutes": cart_data["eta_minutes"],
        "requires_high_value_confirm": high_val,
        "budget_exceeded": cart_data["total_amount"] > profile.default_budget,
        "message": (
            f"Order total is ₹{cart_data['total_amount']} (above ₹{HIGH_VALUE_THRESHOLD_INR}). Explicit second confirmation required."
            if high_val
            else "Order preview ready. Pass confirmation_id to place_order after user confirms."
        ),
    }


def place_order(
    db: Session,
    user: User,
    confirmation_id: str,
    *,
    confirm_high_value: bool = False,
) -> dict[str, Any]:
    if not confirmation_id or not confirmation_id.strip():
        raise GuardrailViolation("MISSING_CONFIRMATION_ID", "place_order requires a valid confirmation_id.")

    conf = db.scalar(
        select(Confirmation).where(
            Confirmation.id == confirmation_id.strip(),
            Confirmation.user_id == user.id,
        )
    )
    if not conf:
        raise GuardrailViolation("INVALID_CONFIRMATION_ID", "Invalid confirmation_id for this user.")
    if conf.used:
        raise GuardrailViolation("CONFIRMATION_ALREADY_USED", "This confirmation_id has already been used.")

    now = utcnow()
    exp = conf.expires_at if conf.expires_at.tzinfo else conf.expires_at.replace(tzinfo=timezone.utc)
    if now > exp:
        raise GuardrailViolation("CONFIRMATION_EXPIRED", "This confirmation_id has expired. Call preview_order again.")

    current_cart = view_cart(db, user)
    if not current_cart["items"] or _cart_hash(current_cart) != conf.cart_hash:
        raise GuardrailViolation("CART_CHANGED", "Cart changed since preview_order. Call preview_order again.")

    if requires_high_value_confirm(conf.total_amount) and not confirm_high_value:
        raise GuardrailViolation(
            "HIGH_VALUE_CONFIRMATION_REQUIRED",
            f"Order total ₹{conf.total_amount} exceeds ₹{HIGH_VALUE_THRESHOLD_INR}. Re-confirm with confirm_high_value=true.",
            {"total_amount": conf.total_amount, "threshold": HIGH_VALUE_THRESHOLD_INR},
        )

    snap = conf.cart_snapshot
    rest = db.scalar(select(Restaurant).where(Restaurant.id == snap["restaurant_id"]))
    if not rest or not rest.is_open:
        raise GuardrailViolation("RESTAURANT_CLOSED", f"Restaurant '{snap['restaurant_name']}' is closed.")

    profile = user.profile
    for item in snap["items"]:
        dish = db.scalar(select(Dish).where(Dish.id == item["dish_id"]))
        if not dish:
            raise ValueError(f"Dish '{item['dish_id']}' not found.")
        validate_dish_for_profile(
            user_diet=profile.diet,
            user_allergens=list(profile.allergens or []),
            dish_id=dish.id,
            dish_name=dish.name,
            dish_veg_type=dish.veg_type,
            dish_jain_friendly=dish.jain_friendly,
            dish_allergens=list(dish.allergens or []),
            restaurant_id=rest.id,
            restaurant_name=rest.name,
            restaurant_is_open=rest.is_open,
        )

    order_id = f"ORD-{uuid.uuid4().hex[:8].upper()}"
    conf.used = True
    order = Order(
        id=order_id,
        user_id=user.id,
        restaurant_id=snap["restaurant_id"],
        restaurant_name=snap["restaurant_name"],
        items=snap["items"],
        subtotal=int(snap["subtotal"]),
        delivery_fee=int(snap["delivery_fee"]),
        total_amount=int(snap["total_amount"]),
        delivery_address=conf.delivery_address,
        eta_minutes=int(snap["eta_minutes"]),
        status="PLACED",
        placed_at=now,
    )
    db.add(order)

    cart = db.scalar(select(Cart).where(Cart.user_id == user.id))
    if cart:
        cart.items.clear()
        cart.restaurant_id = None

    db.commit()
    db.refresh(order)
    return _serialize_order(order)


def _serialize_order(order: Order) -> dict[str, Any]:
    live_status = compute_order_status(order)
    placed = order.placed_at if order.placed_at.tzinfo else order.placed_at.replace(tzinfo=timezone.utc)
    return {
        "order_id": order.id,
        "user_id": order.user_id,
        "restaurant_id": order.restaurant_id,
        "restaurant_name": order.restaurant_name,
        "items": order.items,
        "subtotal": order.subtotal,
        "delivery_fee": order.delivery_fee,
        "total_amount": order.total_amount,
        "delivery_address": order.delivery_address,
        "eta_minutes": order.eta_minutes,
        "status": live_status,
        "placed_at": placed.isoformat(),
    }


def track_order(db: Session, user: User, order_id: str) -> dict[str, Any]:
    order = db.scalar(
        select(Order).where(Order.id == order_id.strip(), Order.user_id == user.id)
    )
    if not order:
        raise ValueError(f"Order '{order_id}' not found for this user.")
    return _serialize_order(order)


def list_orders(db: Session, user: User) -> list[dict[str, Any]]:
    orders = db.scalars(
        select(Order).where(Order.user_id == user.id).order_by(Order.placed_at.desc()).limit(20)
    ).all()
    return [_serialize_order(o) for o in orders]


def cancel_order(db: Session, user: User, order_id: str) -> dict[str, Any]:
    order = db.scalar(
        select(Order).where(Order.id == order_id.strip(), Order.user_id == user.id)
    )
    if not order:
        raise ValueError(f"Order '{order_id}' not found for this user.")
    live_status = compute_order_status(order)
    if live_status in ("OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"):
        raise GuardrailViolation(
            "CANNOT_CANCEL",
            f"Order '{order_id}' is already {live_status} and cannot be cancelled.",
            {"status": live_status},
        )
    order.status = "CANCELLED"
    order.cancelled_at = utcnow()
    db.commit()
    db.refresh(order)
    return _serialize_order(order)
