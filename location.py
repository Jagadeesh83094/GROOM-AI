"""Resolve Indian postal PIN codes to approximate coordinates for product availability."""
import re
import requests

def resolve_india_pincode(pincode):
    pin = str(pincode or "").strip()
    if not re.fullmatch(r"\d{6}", pin):
        return {"ok": False, "error": "Enter a valid 6-digit Indian PIN code."}
    try:
        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"postalcode": pin, "country": "India", "format": "jsonv2", "limit": 1},
            headers={"User-Agent": "GROOM-AI/0.1 (postal-area lookup)"},
            timeout=(5, 15),
        )
        response.raise_for_status()
        results = response.json()
        if not results:
            return {"ok": False, "error": "We couldn't find that PIN code. Check it or try another one."}
        item = results[0]
        return {"ok": True, "lat": float(item["lat"]), "lon": float(item["lon"]), "label": item.get("display_name", f"PIN {pin}")}
    except requests.Timeout:
        return {"ok": False, "error": "The location lookup timed out. Please try again."}
    except (requests.RequestException, ValueError, KeyError):
        return {"ok": False, "error": "We couldn't resolve that PIN code right now. Please try again later."}
