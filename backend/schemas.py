"""Pydantic v2 request and response schemas for Stage 2."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

DietType = Literal["veg", "jain", "eggetarian", "nonveg"]


class SignupRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    name: str = Field(default="Twiggy User", min_length=1, max_length=120)
    city: str = Field(default="Bengaluru")
    address: str | None = None
    lat: float | None = None
    lng: float | None = None
    diet: DietType = "veg"
    allergens: list[str] = Field(default_factory=list)
    default_budget: int = Field(default=500, ge=50, le=50000)


class LoginRequest(BaseModel):
    email: str
    password: str


class EvalTokenRequest(BaseModel):
    diet: DietType = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str = "Bengaluru"
    budget: int = Field(default=500, ge=50, le=50000)
    name: str = "Eval User"
    address: str | None = None
    lat: float | None = None
    lng: float | None = None


class ProfileUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    city: str | None = None
    address: str | None = None
    lat: float | None = None
    lng: float | None = None
    diet: DietType | None = None
    allergens: list[str] | None = None
    default_budget: int | None = Field(default=None, ge=50, le=50000)


class AddToCartRequest(BaseModel):
    dish_id: str = Field(..., min_length=1)
    quantity: int = Field(default=1, ge=1, le=50)
    replace_cart_if_different_restaurant: bool = False


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(..., ge=0, le=50)


class PreviewOrderRequest(BaseModel):
    delivery_address: str | None = None


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(..., min_length=1)
    confirm_high_value: bool = False
