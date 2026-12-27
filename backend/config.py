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

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
