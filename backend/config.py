"""Application constants and city coordinates for Twiggy Genie."""

from __future__ import annotations

import os

CITY_CENTERS: dict[str, tuple[float, float]] = {
    "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707),
    "Pune": (18.5204, 73.8567),
}

VALID_DIETS = ("veg", "jain", "eggetarian", "nonveg")
HIGH_VALUE_THRESHOLD_INR = 2000
CONFIRMATION_TTL_SECONDS = 600
ORDER_STEP_SECONDS = float(os.environ.get("TWIGGY_ORDER_STEP_SECONDS", "6.0"))

ORDER_STATUSES = [
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED",
]
