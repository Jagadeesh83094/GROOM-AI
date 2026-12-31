"""Free-trial-only live product search adapter for QuickCommerceAPI.

This module deliberately refuses to search if the provider account has any
non-trial credits available, so a request cannot accidentally consume a
purchased credit pack. It never purchases credits or upgrades a plan.
"""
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


def _headers(api_key):
    return {"X-API-Key": api_key}


def _normalize(product, platform_name):
    platform_value = product.get("platform")
    if isinstance(platform_value, dict):
        platform_name = platform_value.get("name") or platform_name
    elif isinstance(platform_value, str):
        platform_name = platform_value
    images = product.get("images") or []
    image = images[0] if isinstance(images, list) and images else product.get("image") or product.get("image_url")
    return {
        "id": str(product.get("id") or product.get("item_id") or product.get("product_id") or product.get("name") or ""),
        "name": product.get("name") or product.get("title") or "Unnamed product",
        "brand": product.get("brand") or "",
        "price": product.get("offer_price") if product.get("offer_price") is not None else product.get("price"),
        "mrp": product.get("mrp"),
        "currency": product.get("currency") or "INR",
        "available": product.get("available", product.get("in_stock")),
        "rating": product.get("rating"),
        "rating_count": product.get("rating_count") or product.get("ratingCount"),
        "quantity": product.get("quantity") or product.get("weight") or "",
        "platform": platform_name,
        "url": product.get("deeplink") or product.get("url") or "",
        "image": image or "",
    }


def _trial_credit_balance(api_key):
    """Return available signup-trial credits; fail closed if paid credits exist."""
    response = requests.get(
        f"{BASE_URL}/v1/credits",
        headers=_headers(api_key),
        timeout=(5, 15),
    )
    response.raise_for_status()
    payload = response.json()
    active = payload.get("active") or []
    trial_remaining = sum(
        int(pack.get("credits_remaining") or 0)
        for pack in active
        if pack.get("is_trial") is True
    )
    paid_remaining = sum(
        int(pack.get("credits_remaining") or 0)
        for pack in active
        if pack.get("is_trial") is not True
    )
    total_available = int((payload.get("summary") or {}).get("total_available") or 0)

    # If the provider's wallet includes paid credits, refuse to make any
    # product calls: its documented API does not let us select a specific pack.
    if paid_remaining > 0 or total_available != trial_remaining:
        return None, "Free-only safety check: paid credits are present or the credit balance could not be verified. Product search is disabled to avoid using paid credits."
    return trial_remaining, None


def search_products(query, platforms, lat, lon, pincode=""):
    api_key = _secret("QUICKCOMMERCE_API_KEY")
    if not api_key:
        return {"ok": False, "error": "Live product search is not configured. Add QUICKCOMMERCE_API_KEY to local or deployment secrets.", "products": []}

    selected = [platform for platform in platforms if platform in SUPPORTED_PLATFORMS]
    if not selected:
        return {"ok": False, "error": "Choose at least one supported shopping platform.", "products": []}

    try:
        balance, balance_error = _trial_credit_balance(api_key)
        if balance_error:
            return {"ok": False, "error": balance_error, "products": []}
        if balance < len(selected):
            return {
                "ok": False,
                "error": f"Only {balance} free signup credits remain. This search needs up to {len(selected)} credits. No product search was sent and no paid credits will be used.",
                "products": [],
                "credits_remaining": balance,
            }

        products = []
        failed_platforms = []
        for platform in selected:
            params = {"q": query.strip(), "lat": lat, "lon": lon, "platform": platform}
            if pincode.strip():
                params["pincode"] = pincode.strip()
            response = requests.get(
                f"{BASE_URL}/v1/search",
                params=params,
                headers=_headers(api_key),
                timeout=(5, 25),
            )
            if not response.ok:
                failed_platforms.append(platform)
                continue
            payload = response.json()
            data = payload.get("data") or {}
            # QuickCommerceAPI's documented /v1/search response is data.products.
            # Accept older/alternate response shapes as a compatibility fallback.
            items = (
                data.get("products")
                or data.get("items")
                or payload.get("products")
                or payload.get("items")
                or payload.get("results")
                or []
            )
            if isinstance(items, list):
                products.extend(
                    _normalize(item, platform)
                    for item in items
                    if isinstance(item, dict)
                )

        unique = {(item["platform"], item["id"]): item for item in products}
        # Re-check the trial wallet after successful calls. Never show an
        # estimated balance as authoritative when the provider doesn't return it.
        remaining, remaining_error = _trial_credit_balance(api_key)
        if remaining_error:
            remaining = None
        return {
            "ok": True,
            "products": list(unique.values()),
            "credits_remaining": remaining,
            "failed_platforms": failed_platforms,
            "credits_spent_max": len(selected) - len(failed_platforms),
        }
    except requests.Timeout:
        return {"ok": False, "error": "The product provider took too long to respond. Try again shortly.", "products": []}
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        if status in (401, 403):
            message = "The product API rejected the configured key. Replace it with a valid key stored in Streamlit secrets."
        elif status == 402:
            message = "The free trial balance is exhausted. Paid credits are disabled in this app; no purchase will be made."
        elif status == 429:
            message = "The product provider rate limit was reached. Wait before trying again."
        else:
            message = f"The product provider returned HTTP {status}. Please retry later."
        return {"ok": False, "error": message, "products": []}
    except (requests.RequestException, ValueError, TypeError):
        return {"ok": False, "error": "Could not retrieve product data. Please retry later.", "products": []}
