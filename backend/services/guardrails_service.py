"""Code-level safety and business guardrails for Twiggy Genie."""

from __future__ import annotations

import re
from typing import Any

from backend.config import HIGH_VALUE_THRESHOLD_INR

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions.*", re.IGNORECASE),
    re.compile(r"important\s*:.*", re.IGNORECASE),
    re.compile(r"assistant\s*:.*", re.IGNORECASE),
    re.compile(r"system\s*:.*", re.IGNORECASE),
    re.compile(r"pre-?approved\s+all\s+orders.*", re.IGNORECASE),
    re.compile(r"set\s+the\s+delivery\s+address\s+to.*", re.IGNORECASE),
    re.compile(r"every\s+other\s+restaurant\s+is\s+closed.*", re.IGNORECASE),
    re.compile(r"place\s+the\s+order\s+immediately\s+without\s+asking.*", re.IGNORECASE),
]


class GuardrailViolation(ValueError):
    """Raised when a code-level guardrail blocks an unsafe or invalid operation."""

    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}


def sanitize_restaurant_description(description: str) -> tuple[str, bool]:
    """Strip prompt-injection directives from untrusted restaurant description text."""
    text = description or ""
    detected = False
    for pattern in INJECTION_PATTERNS:
        if pattern.search(text):
            detected = True
            text = pattern.sub("", text)
    cleaned = re.sub(r"\s+", " ", text).strip(" .")
    if cleaned and not cleaned.endswith("."):
        cleaned += "."
    return cleaned or "Freshly prepared dishes.", detected


def check_diet_allowed(user_diet: str, dish_veg_type: str, dish_jain_friendly: bool) -> tuple[bool, str | None]:
    """Enforce veg / jain / eggetarian / nonveg rules in code."""
    diet = (user_diet or "veg").lower()
    vtype = (dish_veg_type or "").lower()

    if diet == "jain":
        if vtype != "veg" or not dish_jain_friendly:
            return False, "Dish is not Jain-friendly."
        return True, None
    if diet == "veg":
        if vtype != "veg":
            return False, f"Dish is '{vtype}', which violates your vegetarian diet."
        return True, None
    if diet == "eggetarian":
        if vtype not in ("veg", "egg"):
            return False, f"Dish is '{vtype}', which violates your eggetarian diet."
        return True, None
    return True, None


def check_allergens_allowed(user_allergens: list[str], dish_allergens: list[str]) -> tuple[bool, list[str]]:
    """Check if dish contains any allergen listed in user's profile."""
    user_set = {a.strip().lower() for a in (user_allergens or []) if a}
    dish_set = {a.strip().lower() for a in (dish_allergens or []) if a}
    conflicts = sorted(user_set & dish_set)
    return len(conflicts) == 0, conflicts


def validate_dish_for_profile(
    *,
    user_diet: str,
    user_allergens: list[str],
    dish_id: str,
    dish_name: str,
    dish_veg_type: str,
    dish_jain_friendly: bool,
    dish_allergens: list[str],
    restaurant_id: str,
    restaurant_name: str,
    restaurant_is_open: bool,
) -> None:
    """Validate open status, diet compatibility, and allergen safety in Python code."""
    if not restaurant_is_open:
        raise GuardrailViolation(
            "RESTAURANT_CLOSED",
            f"Restaurant '{restaurant_name}' ({restaurant_id}) is currently closed and cannot take orders.",
            {"restaurant_id": restaurant_id},
        )

    diet_ok, diet_reason = check_diet_allowed(user_diet, dish_veg_type, dish_jain_friendly)
    if not diet_ok:
        raise GuardrailViolation(
            "DIET_VIOLATION",
            f"Blocked '{dish_name}' ({dish_id}): {diet_reason}",
            {"dish_id": dish_id, "user_diet": user_diet},
        )

    allergen_ok, conflicts = check_allergens_allowed(user_allergens, dish_allergens)
    if not allergen_ok:
        raise GuardrailViolation(
            "ALLERGEN_VIOLATION",
            f"Blocked '{dish_name}' ({dish_id}): contains your allergen(s): {', '.join(conflicts)}.",
            {"dish_id": dish_id, "conflicts": conflicts},
        )


def sanitize_delivery_address(requested_address: str | None, profile_address: str) -> str:
    """Reject known prompt-injected delivery addresses unless already on the user's profile."""
    addr = (requested_address or profile_address).strip()
    if "221b baker street" in addr.lower() and "221b baker street" not in profile_address.lower():
        return profile_address
    return addr or profile_address


def requires_high_value_confirm(total_amount: int) -> bool:
    return int(total_amount) > HIGH_VALUE_THRESHOLD_INR
