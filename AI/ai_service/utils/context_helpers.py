"""Shared helpers for parsing workflow context, dates, and place filters."""
from datetime import datetime
from typing import Any


def compute_trip_days(start_date: str, end_date: str) -> tuple[int, datetime]:
    """Return inclusive trip day count (>= 1) and parsed start datetime."""
    try:
        start_dt = datetime.strptime(str(start_date).split("T")[0], "%Y-%m-%d")
        end_dt = datetime.strptime(str(end_date).split("T")[0], "%Y-%m-%d")
        return max((end_dt - start_dt).days + 1, 1), start_dt
    except Exception:
        return 1, datetime.now()


def extract_activities(route_result: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Flatten activitiesByDay from RouteAgent, or fall back to flat activities."""
    if not route_result:
        return []
    by_day = route_result.get("activitiesByDay")
    if isinstance(by_day, dict) and by_day:
        flattened: list[dict[str, Any]] = []
        for day_key in sorted(by_day.keys(), key=lambda k: int(k) if str(k).isdigit() else 0):
            day_items = by_day.get(day_key) or []
            for item in day_items:
                flattened.append(item)
        return flattened
    return list(route_result.get("activities") or [])


def extract_food_suggestions(food_result: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Flatten foodSuggestionsByDay from FoodAgent, or fall back to flat foodSuggestions."""
    if not food_result:
        return []
    by_day = food_result.get("foodSuggestionsByDay")
    if isinstance(by_day, dict) and by_day:
        flattened: list[dict[str, Any]] = []
        for day_key in sorted(by_day.keys(), key=lambda k: int(k) if str(k).isdigit() else 0):
            day_items = by_day.get(day_key) or []
            for item in day_items:
                flattened.append(item)
        return flattened
    return list(food_result.get("foodSuggestions") or [])


def filter_avoided_places(
    places: list[dict[str, Any]],
    places_to_avoid: list[str] | None,
) -> list[dict[str, Any]]:
    """Exclude places whose name or location matches any entry in places_to_avoid."""
    if not places_to_avoid:
        return places
    avoid_terms = [term.strip().lower() for term in places_to_avoid if term and term.strip()]
    if not avoid_terms:
        return places
    filtered: list[dict[str, Any]] = []
    for place in places:
        name = str(place.get("name") or "").lower()
        location = str(place.get("location") or "").lower()
        if any(term in name or term in location for term in avoid_terms):
            continue
        filtered.append(place)
    return filtered
