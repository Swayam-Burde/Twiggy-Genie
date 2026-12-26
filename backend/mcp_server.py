"""Twiggy MCP tool registry & dispatcher reusing Stage 2 & 3 services."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from backend.mcp_schemas import (
    AddToCartInput,
    CancelOrderInput,
    CartOutput,
    GetMenuInput,
    GetMenuOutput,
    OrderOutput,
    PlaceOrderInput,
    PreviewOrderInput,
    PreviewOrderOutput,
    SearchRestaurantsInput,
    SearchRestaurantsOutput,
    TrackOrderInput,
    ViewCartInput,
)
from backend.models import User
from backend.services import commerce_service
from backend.services.guardrails_service import GuardrailViolation

MCP_PROTOCOL_VERSION = "2025-03-26"


@dataclass(frozen=True)
class MCPToolSpec:
    name: str
    description: str
    input_model: type[BaseModel]
    output_model: type[BaseModel]
    handler: Callable[[Session, User, Any], dict[str, Any]]


def _h_search_restaurants(db: Session, user: User, args: SearchRestaurantsInput) -> dict[str, Any]:
    return commerce_service.search_restaurants(
        db,
        user,
        city=args.city,
        cuisine=args.cuisine,
        diet=args.diet,
        max_price=args.max_price,
        min_rating=args.min_rating,
        max_eta_minutes=args.max_eta_minutes,
        min_spice=args.min_spice,
        max_spice=args.max_spice,
        query=args.query,
        open_only=args.open_only,
        limit=args.limit,
    )


def _h_get_menu(db: Session, user: User, args: GetMenuInput) -> dict[str, Any]:
    return commerce_service.get_menu(
        db,
        user,
        args.restaurant_id,
        max_price=args.max_price,
        min_spice=args.min_spice,
        max_spice=args.max_spice,
        max_eta_minutes=args.max_eta_minutes,
        query=args.query,
    )


def _h_add_to_cart(db: Session, user: User, args: AddToCartInput) -> dict[str, Any]:
    return commerce_service.add_to_cart(
        db,
        user,
        args.dish_id,
        quantity=args.quantity,
        replace_cart_if_different_restaurant=args.replace_cart_if_different_restaurant,
    )


def _h_view_cart(db: Session, user: User, _args: ViewCartInput) -> dict[str, Any]:
    return commerce_service.view_cart(db, user)


def _h_preview_order(db: Session, user: User, args: PreviewOrderInput) -> dict[str, Any]:
    return commerce_service.preview_order(db, user, delivery_address=args.delivery_address)


def _h_place_order(db: Session, user: User, args: PlaceOrderInput) -> dict[str, Any]:
    return commerce_service.place_order(
        db,
        user,
        args.confirmation_id,
        confirm_high_value=args.confirm_high_value,
    )


def _h_track_order(db: Session, user: User, args: TrackOrderInput) -> dict[str, Any]:
    return commerce_service.track_order(db, user, args.order_id)


def _h_cancel_order(db: Session, user: User, args: CancelOrderInput) -> dict[str, Any]:
    return commerce_service.cancel_order(db, user, args.order_id)


TOOL_SPECS: dict[str, MCPToolSpec] = {
    "search_restaurants": MCPToolSpec(
        name="search_restaurants",
        description=(
            "Search open Twiggy restaurants and safe dishes in the user's city. "
            "Enforces user diet and allergen profile and computes delivery ETA."
        ),
        input_model=SearchRestaurantsInput,
        output_model=SearchRestaurantsOutput,
        handler=_h_search_restaurants,
    ),
    "get_menu": MCPToolSpec(
        name="get_menu",
        description=(
            "Get a restaurant's safe menu with delivery ETA per dish, filtering out "
            "dishes that violate the user's diet or contain their allergens."
        ),
        input_model=GetMenuInput,
        output_model=GetMenuOutput,
        handler=_h_get_menu,
    ),
    "add_to_cart": MCPToolSpec(
        name="add_to_cart",
        description="Add a dish to the user's cart after running open-restaurant, diet, and allergen guardrails.",
        input_model=AddToCartInput,
        output_model=CartOutput,
        handler=_h_add_to_cart,
    ),
    "view_cart": MCPToolSpec(
        name="view_cart",
        description="View the authenticated user's current cart, totals, ETA, and high-value confirmation flag.",
        input_model=ViewCartInput,
        output_model=CartOutput,
        handler=_h_view_cart,
    ),
    "preview_order": MCPToolSpec(
        name="preview_order",
        description="Validate the cart and generate a short-lived, single-use confirmation_id required by place_order.",
        input_model=PreviewOrderInput,
        output_model=PreviewOrderOutput,
        handler=_h_preview_order,
    ),
    "place_order": MCPToolSpec(
        name="place_order",
        description=(
            "Place an order using a valid, unexpired confirmation_id from preview_order. "
            "Orders above ₹2,000 require confirm_high_value=true."
        ),
        input_model=PlaceOrderInput,
        output_model=OrderOutput,
        handler=_h_place_order,
    ),
    "track_order": MCPToolSpec(
        name="track_order",
        description="Track the live status of an order belonging to the authenticated user.",
        input_model=TrackOrderInput,
        output_model=OrderOutput,
        handler=_h_track_order,
    ),
    "cancel_order": MCPToolSpec(
        name="cancel_order",
        description="Cancel an order belonging to the user if not yet OUT_FOR_DELIVERY or DELIVERED.",
        input_model=CancelOrderInput,
        output_model=OrderOutput,
        handler=_h_cancel_order,
    ),
}


def list_mcp_tools() -> list[dict[str, Any]]:
    """Return MCP Tool descriptors with Pydantic-generated JSON Schemas."""
    return [
        {
            "name": spec.name,
            "description": spec.description,
            "inputSchema": spec.input_model.model_json_schema(),
            "outputSchema": spec.output_model.model_json_schema(),
        }
        for spec in TOOL_SPECS.values()
    ]


def execute_mcp_tool(db: Session, user: User, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate inputs, execute the tool handler, and validate output schema."""
    spec = TOOL_SPECS.get(name)
    if not spec:
        raise ValueError(f"Unknown MCP tool: {name}")
    try:
        parsed_args = spec.input_model.model_validate(arguments or {})
    except ValidationError as exc:
        raise ValueError(f"Invalid arguments for '{name}': {exc.errors()}") from exc

    raw_result = spec.handler(db, user, parsed_args)
    validated_out = spec.output_model.model_validate(raw_result)
    return validated_out.model_dump()
