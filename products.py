"""Live product search adapter for QuickCommerceAPI."""
import os
import requests

BASE_URL = "https://api.quickcommerceapi.com"
SUPPORTED_PLATFORMS = ["Nykaa", "Amazon", "Myntra", "Tira", "Purplle"]

def _secret(name, default=""):
    value = os.getenv(name, "")
    if value:
        return value
    try:
        import streamlit as st
        return str(st.secrets.get(name, default))
    except Exception:
        return default

def provider_configured():
    return bool(_secret("QUICKCOMMERCE_API_KEY"))

def _normalize(product, platform_name):
    platform_value = product.get("platform")
    if isinstance(platform_value, dict):
        platform_name = platform_value.get("name") or platform_name
    elif isinstance(platform_value, str):
        platform_name = platform_value
    images = product.get("images") or []
    image = images[0] if isinstance(images, list) and images else product.get("image")
    return {"id":str(product.get("id") or product.get("item_id") or product.get("name") or ""), "name":product.get("name") or product.get("title") or "Unnamed product", "brand":product.get("brand") or "", "price":product.get("offer_price") if product.get("offer_price") is not None else product.get("price"), "mrp":product.get("mrp"), "currency":product.get("currency") or "INR", "available":product.get("available"), "rating":product.get("rating"), "rating_count":product.get("rating_count") or product.get("ratingCount"), "quantity":product.get("quantity") or "", "platform":platform_name, "url":product.get("deeplink") or product.get("url") or "", "image":image or ""}

def search_products(query, platforms, lat, lon, pincode=""):
    api_key = _secret("QUICKCOMMERCE_API_KEY")
    if not api_key:
        return {"ok":False, "error":"Live product search is not configured yet. Add QUICKCOMMERCE_API_KEY to your local or deployment secrets.", "products":[]}
    selected = [p for p in platforms if p in SUPPORTED_PLATFORMS]
    if not selected:
        return {"ok":False, "error":"Choose at least one supported shopping platform.", "products":[]}
    params = {"q":query.strip(), "lat":lat, "lon":lon, "platforms":",".join(selected)}
    if pincode.strip():
        params["pincode"] = pincode.strip()
    try:
        response = requests.get(f"{BASE_URL}/v1/groupsearch", params=params, headers={"X-API-Key":api_key}, timeout=(5,25))
        response.raise_for_status()
        payload = response.json()
        data = payload.get("data") or {}
        products = []
        for platform_name, items in (data.get("results") or {}).items():
            if isinstance(items, list):
                products.extend(_normalize(item, platform_name) for item in items if isinstance(item, dict))
        if not products and data.get("groups"):
            for group in data["groups"]:
                for item in group.get("data", []):
                    if isinstance(item, dict):
                        platform = item.get("platform") or {}
                        products.append(_normalize(item, platform.get("name", "Shopping platform")))
        unique = {(p["platform"], p["id"]):p for p in products}
        return {"ok":True, "products":list(unique.values()), "credits_remaining":payload.get("credits_remaining"), "failed_platforms":data.get("failed_platforms") or []}
    except requests.Timeout:
        return {"ok":False, "error":"The product provider took too long to respond. Try again shortly.", "products":[]}
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        if status in (401,403):
            message = "The product API rejected the configured key. Check QUICKCOMMERCE_API_KEY."
        elif status == 429:
            message = "The product API rate or credit limit was reached. Check your provider dashboard."
        else:
            message = f"The product provider returned HTTP {status}. Please retry later."
        return {"ok":False, "error":message, "products":[]}
    except (requests.RequestException, ValueError):
        return {"ok":False, "error":"Could not retrieve product data. Please retry later.", "products":[]}
