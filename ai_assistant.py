"""Gemini API integration for GROOM AI.

Uses Google's Gemini Developer API directly over HTTPS. It does not configure
Cloud Billing, purchase credits, or switch to a paid provider/model.
The API key must belong to a Google AI Studio project that remains on Free Tier.
"""
import requests

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


def gemini_configured(api_key):
    return bool(api_key and str(api_key).strip())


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
        "when needed. Keep answers friendly and actionable. "
        f"Saved grooming profile: {profile}"
    )

    contents = []
    # Bound context so a long saved conversation cannot create unexpectedly large requests.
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
        "generationConfig": {
            "temperature": 0.5,
            "maxOutputTokens": 800,
        },
    }
    try:
        response = requests.post(
            f"{API_BASE}/{model}:generateContent",
            params={"key": api_key},
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=(10, 75),
        )
        if response.status_code == 403:
            return ("Google rejected this API request. Check that the key belongs to an eligible "
                    "Google AI Studio Free Tier project and that the Gemini API is enabled. "
                    "Do not enable billing or upgrade to a paid tier.")
        if response.status_code == 429:
            return ("The Gemini Free Tier request limit has been reached for now. Please wait "
                    "before trying again. GROOM AI will not switch to a paid tier.")
        if response.status_code == 503:
            return "Gemini is temporarily busy. Please try again in a little while."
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
        return "Gemini took too long to respond. Please try again shortly."
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        return f"Gemini request failed with HTTP {status}. Check the API key and Free Tier availability."
    except (requests.RequestException, ValueError, TypeError):
        return "GROOM AI couldn't connect to Gemini right now. Please try again shortly."
