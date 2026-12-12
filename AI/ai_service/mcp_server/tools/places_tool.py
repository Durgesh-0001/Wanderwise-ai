"""
MCP Tool: find_places
Returns attractions, indoor backups, markets, and cafes for a destination.
Mock implementation — ready to swap for a live Places API (e.g., Google Places, Foursquare).
"""
import logging
import os
import httpx
from ai_service.config.settings import settings
from ai_service.schemas.domain import PlacesResult, PlaceItem

logger = logging.getLogger("mcp.places_tool")

# ---------------------------------------------------------------------------
# Curated mock places catalogue — indexed by destination + category.
# ---------------------------------------------------------------------------
_PLACES_CATALOGUE: dict[str, list[dict]] = {
    # ── Outdoor Attractions ──────────────────────────────────────────────
    "delhi:attraction": [
        {"name": "India Gate", "category": "attraction", "location": "Kartavya Path, New Delhi",
         "entry_fee": 0.0, "avg_duration_minutes": 60, "tags": ["iconic", "monument", "park"], "is_indoor": False, "latitude": 28.6129, "longitude": 77.2295},
        {"name": "Qutub Minar", "category": "attraction", "location": "Mehrauli, Delhi",
         "entry_fee": 40.0, "avg_duration_minutes": 90, "tags": ["UNESCO", "heritage", "history"], "is_indoor": False, "latitude": 28.5245, "longitude": 77.1855},
        {"name": "Humayun's Tomb", "category": "attraction", "location": "Nizamuddin East, Delhi",
         "entry_fee": 40.0, "avg_duration_minutes": 75, "tags": ["UNESCO", "Mughal", "garden"], "is_indoor": False, "latitude": 28.5933, "longitude": 77.2507},
        {"name": "Lodhi Garden", "category": "attraction", "location": "Lodhi Road, Delhi",
         "entry_fee": 0.0, "avg_duration_minutes": 60, "tags": ["park", "heritage", "morning walk"], "is_indoor": False, "latitude": 28.5931, "longitude": 77.2197},
        {"name": "Red Fort", "category": "attraction", "location": "Chandni Chowk, Delhi",
         "entry_fee": 35.0, "avg_duration_minutes": 120, "tags": ["UNESCO", "Mughal", "history"], "is_indoor": False, "latitude": 28.6562, "longitude": 77.2410},
        {"name": "Akshardham Temple", "category": "attraction", "location": "Noida More, Delhi",
         "entry_fee": 0.0, "avg_duration_minutes": 180, "tags": ["spiritual", "architecture"], "is_indoor": False, "latitude": 28.6127, "longitude": 77.2773},
    ],
    # ── Indoor Alternatives ──────────────────────────────────────────────
    "delhi:indoor": [
        {"name": "National Museum", "category": "indoor", "location": "Janpath, New Delhi",
         "entry_fee": 20.0, "avg_duration_minutes": 120, "tags": ["museum", "history", "art"], "is_indoor": True},
        {"name": "Crafts Museum", "category": "indoor", "location": "Pragati Maidan, Delhi",
         "entry_fee": 20.0, "avg_duration_minutes": 90, "tags": ["crafts", "culture", "hands-on"], "is_indoor": True},
        {"name": "National Rail Museum", "category": "indoor", "location": "Chanakyapuri, Delhi",
         "entry_fee": 50.0, "avg_duration_minutes": 90, "tags": ["museum", "trains", "kids"], "is_indoor": True},
        {"name": "Indira Gandhi Memorial Museum", "category": "indoor", "location": "Safdarjung Road, Delhi",
         "entry_fee": 0.0, "avg_duration_minutes": 60, "tags": ["museum", "history", "political"], "is_indoor": True},
        {"name": "DLF Promenade Mall", "category": "indoor", "location": "Vasant Kunj, Delhi",
         "entry_fee": 0.0, "avg_duration_minutes": 120, "tags": ["shopping", "food court", "AC"], "is_indoor": True},
        {"name": "Select Citywalk", "category": "indoor", "location": "Saket, Delhi",
         "entry_fee": 0.0, "avg_duration_minutes": 120, "tags": ["shopping", "food", "cinema"], "is_indoor": True},
    ],
    # ── Local Markets ────────────────────────────────────────────────────
    "delhi:market": [
        {"name": "Chandni Chowk Market", "category": "market", "location": "Old Delhi",
         "entry_fee": 0.0, "avg_duration_minutes": 120, "tags": ["street food", "spices", "textiles", "local"], "is_indoor": False},
        {"name": "Dilli Haat", "category": "market", "location": "INA, South Delhi",
         "entry_fee": 30.0, "avg_duration_minutes": 90, "tags": ["handicrafts", "regional food", "cultural"], "is_indoor": False},
        {"name": "Sarojini Nagar Market", "category": "market", "location": "Sarojini Nagar, Delhi",
         "entry_fee": 0.0, "avg_duration_minutes": 60, "tags": ["fashion", "budget shopping", "street food"], "is_indoor": False},
        {"name": "Lajpat Nagar Central Market", "category": "market", "location": "Lajpat Nagar, Delhi",
         "entry_fee": 0.0, "avg_duration_minutes": 75, "tags": ["clothing", "street food", "local vibe"], "is_indoor": False},
        {"name": "Khan Market", "category": "market", "location": "Khan Market, Delhi",
         "entry_fee": 0.0, "avg_duration_minutes": 60, "tags": ["upscale", "books", "cafes", "boutique"], "is_indoor": False},
    ],
    # ── Cafes & Restaurants ──────────────────────────────────────────────
    "delhi:cafe": [
        {"name": "Khan Chacha", "category": "cafe", "location": "Khan Market, Delhi",
         "entry_fee": 0.0, "avg_duration_minutes": 45, "tags": ["Mughlai", "rolls", "kebabs", "local icon"], "is_indoor": True},
        {"name": "Cafe Lota", "category": "cafe", "location": "Crafts Museum, Delhi",
         "entry_fee": 0.0, "avg_duration_minutes": 60, "tags": ["Indian fusion", "breakfast", "outdoor seating"], "is_indoor": False},
        {"name": "Indian Accent", "category": "cafe", "location": "The Lodhi Hotel, Delhi",
         "entry_fee": 0.0, "avg_duration_minutes": 90, "tags": ["fine dining", "modern Indian", "upscale"], "is_indoor": True},
        {"name": "Paranthe Wali Gali", "category": "cafe", "location": "Chandni Chowk, Old Delhi",
         "entry_fee": 0.0, "avg_duration_minutes": 30, "tags": ["street food", "parathas", "heritage", "budget"], "is_indoor": False},
        {"name": "Mamagoto", "category": "cafe", "location": "Khan Market / Connaught Place",
         "entry_fee": 0.0, "avg_duration_minutes": 60, "tags": ["Pan-Asian", "noodles", "casual"], "is_indoor": True},
        {"name": "SodaBottleOpenerWala", "category": "cafe", "location": "Cyber Hub, Gurugram / Khan Market",
         "entry_fee": 0.0, "avg_duration_minutes": 75, "tags": ["Parsi food", "unique", "brunch"], "is_indoor": True},
    ],
}


async def get_exact_coordinates_from_google(place_name: str, city: str) -> dict[str, float] | None:
    """
    Calls Google Geocoding API to resolve a place name and city 
    into exact latitude and longitude.
    """
    api_key = (
        getattr(settings, "google_maps_api_key", "")
        or os.environ.get("GOOGLE_MAPS_API_KEY", "")
    ).strip()

    if not api_key:
        logger.warning("[Geocoding] Google Maps API key is missing. Skipping geocoding.")
        return None

    address_query = f"{place_name}, {city}"
    geocode_url = "https://maps.googleapis.com/maps/api/geocode/json"

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                geocode_url, 
                params={"address": address_query, "key": api_key}
            )
            
            if response.status_code == 200:
                res_data = response.json()
                if res_data.get("status") == "OK" and res_data.get("results"):
                    location = res_data["results"][0]["geometry"]["location"]
                    logger.info(f"[Geocoding] Successfully resolved '{address_query}' to {location}")
                    return {
                        "latitude": float(location["lat"]),
                        "longitude": float(location["lng"])
                    }
    except Exception as e:
        logger.error(f"[Geocoding] Failed to resolve '{address_query}' via Google: {str(e)}")
    
    return None


def _interest_score(place: dict, interests: list[str]) -> int:
    """Returns how many user interests match the place's tags."""
    if not interests:
        return 0
    place_tags = {t.lower() for t in place.get("tags", [])}
    return sum(1 for interest in interests if interest.lower() in place_tags)


def _build_destination_fallback_places(destination: str, category: str, count: int) -> list[dict]:
    """Generate neutral destination-scoped fallback places when LLM lookup is unavailable."""
    city = destination.strip() or "Destination"
    templates = {
        "attraction": [
            (f"{city} Heritage Quarter", f"Old Town, {city}", False, 90, ["heritage", "culture"]),
            (f"{city} Central Park", f"Central {city}", False, 60, ["park", "scenic"]),
            (f"{city} City Museum", f"Museum District, {city}", True, 90, ["museum", "history"]),
            (f"{city} Riverfront Promenade", f"Waterfront, {city}", False, 75, ["scenic", "walk"]),
        ],
        "indoor": [
            (f"{city} City Museum", f"Museum District, {city}", True, 90, ["museum", "history"]),
            (f"{city} Art Gallery", f"Arts Center, {city}", True, 90, ["art", "culture"]),
            (f"{city} Cultural Center", f"Downtown {city}", True, 75, ["culture", "indoor"]),
            (f"{city} Central Mall", f"Commercial Hub, {city}", True, 90, ["shopping", "food"]),
        ],
        "market": [
            (f"{city} Central Bazaar", f"Old Market, {city}", False, 90, ["shopping", "local"]),
            (f"{city} Artisan Market", f"Craft Lane, {city}", False, 75, ["handicrafts", "culture"]),
            (f"{city} Night Market", f"City Square, {city}", False, 90, ["street food", "local"]),
        ],
        "cafe": [
            (f"{city} Heritage Cafe", f"Central {city}", True, 45, ["cafe", "breakfast"]),
            (f"{city} Spice Kitchen", f"Downtown {city}", True, 60, ["local", "lunch"]),
            (f"{city} Courtyard Bistro", f"Old Quarter, {city}", True, 60, ["dinner", "casual"]),
        ],
    }
    pool = templates.get(category, templates["attraction"])
    results = []
    for idx in range(min(count, len(pool))):
        name, loc, is_indoor, duration, tags = pool[idx]
        results.append({
            "name": name,
            "category": category,
            "location": loc,
            "entry_fee": 0.0,
            "avg_duration_minutes": duration,
            "tags": tags,
            "is_indoor": is_indoor,
        })
    return results


async def find_places(
    destination: str,
    category: str = "attraction",
    interests: list[str] | None = None,
    count: int = 6,
) -> PlacesResult:
    """
    MCP Tool Handler — find_places

    Args:
        destination: City/destination name (e.g. "Delhi").
        category:    One of: attraction, indoor, market, cafe.
        interests:   User interests to boost matching places (e.g. ["history", "food"]).
        count:       Number of unique places to generate.

    Returns:
        PlacesResult with a ranked list of PlaceItem entries.
    """
    interests = interests or []
    logger.info(
        f"[find_places] destination='{destination}' category='{category}' "
        f"interests={interests} count={count}"
    )

    cat_key = category.lower()
    lookup_key = f"{destination.lower()}:{cat_key}"

    # If the lookup key is in the catalogue, return it. Otherwise, generate dynamically using LLM.
    if lookup_key in _PLACES_CATALOGUE:
        raw_places = _PLACES_CATALOGUE[lookup_key]
    elif f"{destination.lower().split(',')[0].strip()}:{cat_key}" in _PLACES_CATALOGUE:
        raw_places = _PLACES_CATALOGUE[f"{destination.lower().split(',')[0].strip()}:{cat_key}"]
    else:
        import json
        from ai_service.services.llm_service import llm_service
        try:
            logger.info(f"Destination '{destination}' not in catalog. Requesting custom places from LLM...")
            prompt = f"""Generate a list of {count} real and popular '{category}' options in '{destination}'.
Return ONLY a valid JSON object matching this schema (do not wrap in markdown or any other explanation):
{{
  "places": [
    {{
      "name": "Exact name of the place/attraction",
      "category": "{category}",
      "location": "Specific address or neighbourhood in {destination}",
      "entry_fee": 0.0,
      "avg_duration_minutes": 90,
      "tags": ["tag1", "tag2"],
      "is_indoor": false,
      "latitude": 35.6762,
      "longitude": 139.6503
    }}
  ]
}}

IMPORTANT: The latitude and longitude MUST be the real, accurate GPS coordinates of each place.
For example, Tokyo Tower is at latitude 35.6586, longitude 139.7454.
Do NOT use 0.0 or placeholder values — provide the actual coordinates.
"""
            response_text = await llm_service.generate_response(
                prompt=prompt,
                system_instruction="You are a helpful travel assistant. Always reply with raw valid JSON matching the requested schema. No conversational preamble.",
                structured_json=True
            )
            
            cleaned_text = response_text.strip()
            if cleaned_text.startswith("```"):
                lines = cleaned_text.splitlines()
                if lines and lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].startswith("```"):
                    lines = lines[:-1]
                cleaned_text = "\n".join(lines).strip()
                
            data = json.loads(cleaned_text)
            if isinstance(data, dict) and "places" in data:
                raw_places = data["places"]
            elif isinstance(data, list):
                raw_places = data
            else:
                raise ValueError("Unexpected JSON structure returned from LLM")

            normalized = []
            for item in raw_places:
                if isinstance(item, dict):
                    lat_val = item.get("latitude")
                    lng_val = item.get("longitude")
                    # Accept only plausible coordinate ranges; reject 0,0 or out-of-range
                    if lat_val is not None and lng_val is not None:
                        try:
                            lat_val = float(lat_val)
                            lng_val = float(lng_val)
                            if not (-90 <= lat_val <= 90 and -180 <= lng_val <= 180):
                                lat_val = None
                                lng_val = None
                            if lat_val == 0.0 and lng_val == 0.0:
                                lat_val = None
                                lng_val = None
                        except (TypeError, ValueError):
                            lat_val = None
                            lng_val = None
                    normalized.append({
                        "name": item.get("name") or "Sight",
                        "category": item.get("category") or category,
                        "location": item.get("location") or destination,
                        "entry_fee": float(item.get("entry_fee") or 0.0),
                        "avg_duration_minutes": int(item.get("avg_duration_minutes") or 90),
                        "tags": item.get("tags") or [],
                        "is_indoor": bool(item.get("is_indoor") or False),
                        "latitude": lat_val,
                        "longitude": lng_val,
                    })
                elif isinstance(item, str):
                    normalized.append({
                        "name": item,
                        "category": category,
                        "location": destination,
                        "entry_fee": 0.0,
                        "avg_duration_minutes": 90,
                        "tags": [],
                        "is_indoor": False
                    })
            raw_places = normalized
            logger.info(f"Successfully generated and normalized {len(raw_places)} custom places for '{destination}' using LLM.")
        except Exception as e:
            logger.error(f"Failed to generate custom places from LLM: {str(e)}. Using destination fallback.")
            dest_lower = destination.lower().strip()
            if "delhi" in dest_lower:
                raw_places = _PLACES_CATALOGUE.get(f"delhi:{cat_key}", [])
            else:
                raw_places = _build_destination_fallback_places(destination, cat_key, count)

    # Sort by interest match score (descending), preserving original order on ties
    scored = sorted(raw_places, key=lambda p: _interest_score(p, interests), reverse=True)

    # Resolve exact coordinates using Google Maps if available
    for place_data in scored:
        if not place_data.get("latitude") or not place_data.get("longitude") or (place_data.get("latitude") == 0.0 and place_data.get("longitude") == 0.0):
            exact_coords = await get_exact_coordinates_from_google(
                place_name=place_data.get("name"),
                city=destination
            )
            if exact_coords:
                place_data["latitude"] = exact_coords["latitude"]
                place_data["longitude"] = exact_coords["longitude"]

    places = [PlaceItem(**p) for p in scored]

    logger.info(f"[find_places] Returning {len(places)} places for category='{category}' in '{destination}'")
    return PlacesResult(destination=destination, category=category, places=places)
