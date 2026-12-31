"""Gemini API integration for GROOM AI.

Uses Google's Gemini Developer API directly over HTTPS. It does not configure
Cloud Billing, purchase credits, or switch to a paid provider/model.
The API key must belong to a Google AI Studio project that remains on Free Tier.
"""
import time

import requests

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
RETRYABLE_STATUS_CODES = {500, 502, 503, 504}


def gemini_configured(api_key):
    return bool(api_key and str(api_key).strip())


def _google_error_message(response):
    """Extract a safe, useful Google error description without exposing secrets."""
    try:
        body = response.json()
        error = body.get("error", {}) if isinstance(body, dict) else {}
        message = error.get("message")
        status = error.get("status")
        details = f"{status}: {message}" if status and message else message
        if details:
            return str(details)[:500]
    except (ValueError, TypeError, AttributeError):
        pass
    raw_text = getattr(response, "text", "")\n    return raw_text[:500] if isinstance(raw_text, str) and raw_text else "No error details returned by Google."


def generate_reply(messages, profile, api_key, model="gemini-3.8-flash"):
    if not gemini_configured(api_key):
        return "Live AI is not configured. Add a Gemini API key from a Google AI Studio Free Tier project."

    system_instruction = (
        "You are GROOM AI, a careful general personal-grooming assistant for adults. "
        "Give practical, clear, non-diagnostic skincare, haircare and styling guidance. "
        "Use the user's saved profile when relevant, but do not assume it is medically verified. "
        "Do not diagnose diseases, prescribe medicines, recommend prescription treatments, "
        "promise hair regrowth, or claim certainty from photos. "
        "For severe, persistent, painful, bleeding, sudden or worsening symptoms, recommend "
        "a qualified clinician or dermatologist. Be budget-conscious for India, explain "
        "uncertainty, avoid unnecessary product pushing, and ask a concise clarifying question "
        "when needed. Keep answers friendly and actionable. Prefer a complete answer with 3–6 concise steps, and finish every sentence and list item. Avoid unnecessary introductions or overly long explanations. "
        f"Saved grooming profile: {profile}"
    )

    contents = []
    for message in messages[-12:]:
        role = "model" if message.get("role") == "assistant" else "user"
        content = str(message.get("content") or "").strip()[:4000]
        if content:
            contents.append({"role": role, "parts": [{"text": content}]})

    if not contents:
        return "Please send a grooming question so I can help."

    payload = {
        "systemInstruction": {"parts": [{"text": system_instruction}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.5, "maxOutputTokens": 2048},
    }
    url = f"{API_BASE}/{model}:generateContent"
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}

    # Google recommends bounded exponential backoff for transient 5xx errors.
    # Three total attempts; no alternate or paid model/provider is ever tried.
    for attempt in range(3):
        try:
            response = requests.post(url, json=payload, headers=headers, timeout=(10, 75))
            if response.status_code in RETRYABLE_STATUS_CODES and attempt < 2:
                time.sleep(1 * (2 ** attempt))
                continue
            if response.status_code == 403:
                return ("Google rejected this API request. Check that the key belongs to an eligible "
                        "Google AI Studio Free Tier project and that the Gemini API is enabled. "
                        "Do not enable billing or upgrade to a paid tier.")
            if response.status_code == 429:
                detail = _google_error_message(response)
                return (f"Gemini Free Tier limit or quota restriction: {detail} "
                        "GROOM AI will not switch to a paid tier.")
            if response.status_code in RETRYABLE_STATUS_CODES:
                detail = _google_error_message(response)
                request_id = response.headers.get("x-goog-request-id", "not provided")
                return (f"Google Gemini is still unavailable after 3 attempts "
                        f"(HTTP {response.status_code}). Details: {detail} "
                        f"Request ID: {request_id}. This is usually a Google-side availability "
                        "issue; no paid service was used.")
            response.raise_for_status()
            data = response.json()
            candidates = data.get("candidates") or []
            if candidates:
                parts = (candidates[0].get("content") or {}).get("parts") or []
                answer = "\n".join(
                    part.get("text", "") for part in parts
                    if isinstance(part, dict) and part.get("text")
                ).strip()
                if answer:
                    return answer
            return "Gemini returned an empty response. Please try asking in a different way."
        except requests.Timeout:
            if attempt < 2:
                time.sleep(1 * (2 ** attempt))
                continue
            return "Gemini timed out after 3 attempts. Please try again shortly."
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else "unknown"
            return f"Gemini request failed with HTTP {status}. Check the API key and Free Tier availability."
        except (requests.RequestException, ValueError, TypeError):
            return "GROOM AI couldn't connect to Gemini right now. Please try again shortly."
