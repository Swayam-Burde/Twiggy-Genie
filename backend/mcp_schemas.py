"""Typed Pydantic v2 input and output schemas for all 8 Twiggy MCP tools."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class SearchRestaurantsInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    city: str | None = Field(default=None, description="City name (defaults to user profile city).")
    cuisine: str | None = Field(default=None, description="Cuisine filter, e.g. South Indian, Chinese, Biryani.")
    diet: Literal["veg", "jain", "eggetarian", "nonveg"] | None = Field(default=None)
    max_price: int | None = Field(default=None, ge=1, description="Maximum dish price in INR.")
    min_rating: float | None = Field(default=None, ge=0, le=5)
    max_eta_minutes: int | None = Field(default=None, ge=1, description="Maximum delivery ETA in minutes.")
    min_spice: int | None = Field(default=None, ge=1, le=5)
    max_spice: int | None = Field(default=None, ge=1, le=5)
    query: str | None = Field(default=None, description="Keyword across restaurant and dish names.")
    open_only: bool = Field(default=True, description="Only return open restaurants.")
    limit: int = Field(default=10, ge=1, le=50)


class SearchRestaurantsOutput(BaseModel):
    city: str
    count: int
    total_matches: int
    restaurants: list[dict[str, Any]]


class GetMenuInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    restaurant_id: str = Field(..., min_length=1, description="Restaurant ID, e.g. R001.")
    max_price: int | None = Field(default=None, ge=1)
    min_spice: int | None = Field(default=None, ge=1, le=5)
    max_spice: int | None = Field(default=None, ge=1, le=5)
    max_eta_minutes: int | None = Field(default=None, ge=1)
    query: str | None = None


class GetMenuOutput(BaseModel):
    restaurant: dict[str, Any]
    is_open: bool
    filtered_unsafe_count: int
    dishes: list[dict[str, Any]]


class AddToCartInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dish_id: str = Field(..., min_length=1, description="Dish ID, e.g. D0001.")
    quantity: int = Field(default=1, ge=1, le=50)
    replace_cart_if_different_restaurant: bool = False


class CartOutput(BaseModel):
    items: list[dict[str, Any]]
    restaurant_id: str | None = None
    restaurant_name: str | None = None
    restaurant_is_open: bool = True
    subtotal: int
    delivery_fee: int
    total_amount: int
    eta_minutes: int
    requires_high_value_confirm: bool
    high_value_threshold: int
    item_count: int
    added_dish: dict[str, Any] | None = None


class ViewCartInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PreviewOrderInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    delivery_address: str | None = Field(default=None, description="Optional delivery address override.")


class PreviewOrderOutput(BaseModel):
    confirmation_id: str
    expires_in_seconds: int
    restaurant_id: str
    restaurant_name: str
    items: list[dict[str, Any]]
    subtotal: int
    delivery_fee: int
    total_amount: int
    delivery_address: str
    eta_minutes: int
    requires_high_value_confirm: bool
    budget_exceeded: bool
    message: str


class PlaceOrderInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirmation_id: str = Field(..., min_length=1, description="Confirmation ID returned by preview_order.")
    confirm_high_value: bool = Field(default=False, description="Required true if total > ₹2,000.")


class OrderOutput(BaseModel):
    order_id: str
    user_id: str
    restaurant_id: str
    restaurant_name: str
    items: list[dict[str, Any]]
    subtotal: int
    delivery_fee: int
    total_amount: int
    delivery_address: str
    eta_minutes: int
    status: str
    placed_at: str


class TrackOrderInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_id: str = Field(..., min_length=1, description="Order ID, e.g. ORD-1234ABCD.")


class CancelOrderInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_id: str = Field(..., min_length=1, description="Order ID to cancel.")
