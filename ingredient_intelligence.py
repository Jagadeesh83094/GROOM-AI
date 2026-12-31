"""Explainable cosmetic ingredient checker.

This module only interprets ingredient names supplied by the user. It does not
verify a product label, concentrations, formulation, safety, or medical suitability.
"""

INGREDIENTS = {
    "glycerin": ("Humectant", "Helps attract water to the outer skin layer."),
    "hyaluronic acid": ("Humectant", "Helps the formula hold water and support skin hydration."),
    "sodium hyaluronate": ("Humectant", "A form of hyaluronic acid used for hydration."),
    "ceramide np": ("Skin-conditioning lipid", "Supports the skin barrier."),
    "ceramide ap": ("Skin-conditioning lipid", "Supports the skin barrier."),
    "ceramide eop": ("Skin-conditioning lipid", "Supports the skin barrier."),
    "panthenol": ("Skin-conditioning agent", "Helps condition skin and hair."),
    "petrolatum": ("Occlusive", "Helps reduce water loss from the skin."),
    "dimethicone": ("Skin-conditioning agent", "Can reduce friction and soften the feel of a formula."),
    "niacinamide": ("Skin-conditioning ingredient", "Used in formulas targeting uneven-looking tone and barrier support."),
    "zinc oxide": ("UV filter / skin protectant", "A mineral UV filter in sunscreens."),
    "titanium dioxide": ("UV filter / pigment", "A mineral UV filter in sunscreens."),
    "salicylic acid": ("Exfoliating acid", "A beta-hydroxy acid used in products for oily or blemish-prone skin."),
    "glycolic acid": ("Exfoliating acid", "An alpha-hydroxy acid that exfoliates the skin surface."),
    "lactic acid": ("Exfoliating acid", "An alpha-hydroxy acid used for exfoliation; it can also act as a humectant."),
    "mandelic acid": ("Exfoliating acid", "An alpha-hydroxy acid used for exfoliation."),
    "retinol": ("Retinoid", "A vitamin A derivative used in products targeting skin texture and signs of ageing."),
    "retinal": ("Retinoid", "A vitamin A derivative used in products targeting skin texture and signs of ageing."),
    "tocopherol": ("Antioxidant", "A form of vitamin E used as an antioxidant and skin-conditioning ingredient."),
    "ascorbic acid": ("Antioxidant", "A form of vitamin C used in products targeting uneven-looking tone."),
    "fragrance": ("Fragrance", "Added for scent; fragrance can bother some people with sensitive skin."),
    "parfum": ("Fragrance", "A fragrance label; the exact fragrance mixture is not specified by this name."),
    "alcohol denat": ("Volatile alcohol", "Can make some formulas feel lightweight but may feel drying or irritating for some people."),
    "sd alcohol": ("Volatile alcohol", "Can make some formulas feel lightweight but may feel drying or irritating for some people."),
    "sodium lauryl sulfate": ("Cleansing surfactant", "A strong cleansing surfactant that may feel drying for some skin or scalps."),
    "sodium laureth sulfate": ("Cleansing surfactant", "A cleansing surfactant; tolerance depends on the full formula and individual use."),
    "cocamidopropyl betaine": ("Cleansing surfactant", "A cleansing surfactant; a small number of people may be sensitive to it."),
    "cetearyl alcohol": ("Fatty alcohol / emollient", "A fatty alcohol that helps soften and thicken formulas; it is not the same as drying alcohol."),
    "cetyl alcohol": ("Fatty alcohol / emollient", "A fatty alcohol that helps soften and thicken formulas; it is not the same as drying alcohol."),
    "stearyl alcohol": ("Fatty alcohol / emollient", "A fatty alcohol that helps soften and thicken formulas; it is not the same as drying alcohol."),
}

CAUTION_INGREDIENTS = {
    "fragrance": "Fragrance is listed. If you know fragrance irritates your skin, consider a fragrance-free alternative.",
    "parfum": "Parfum is listed. If you know fragrance irritates your skin, consider a fragrance-free alternative.",
    "alcohol denat": "Denatured alcohol is listed. If your skin is easily dried or irritated, check how the product feels and consider a gentler alternative.",
    "sd alcohol": "SD alcohol is listed. If your skin is easily dried or irritated, check how the product feels and consider a gentler alternative.",
    "sodium lauryl sulfate": "Sodium lauryl sulfate is listed. If your scalp or skin feels dry after cleansing, consider a milder cleanser.",
}

def _normalise_name(value):
    return " ".join(value.strip().lower().replace("_", " ").split())

def analyze_ingredients(ingredients_text, profile=None):
    """Return transparent ingredient matches and cautious profile-aware notes."""
    profile = profile or {}
    raw_items = [item.strip() for item in ingredients_text.replace("\n", ",").replace(";", ",").split(",")]
    supplied = [_normalise_name(item) for item in raw_items if item.strip()]
    matched = []
    unknown = []
    seen = set()
    for item in supplied:
        # Match complete ingredient names, not arbitrary substrings.
        key = next((known for known in sorted(INGREDIENTS, key=len, reverse=True)
                    if item == known or item.startswith(known + " ")), None)
        if key:
            if key not in seen:
                category, explanation = INGREDIENTS[key]
                matched.append({"name": key, "category": category, "explanation": explanation})
                seen.add(key)
        elif item not in unknown:
            unknown.append(item)

    cautions = []
    skin_type = profile.get("skin_type", "Not sure")
    skin_concerns = profile.get("skin_concerns") or []
    for key, note in CAUTION_INGREDIENTS.items():
        if key in seen and (skin_type == "Sensitive" or "Sensitivity" in skin_concerns or key in ("alcohol denat", "sd alcohol") and skin_type == "Dry"):
            cautions.append(note)

    exfoliants = {"salicylic acid", "glycolic acid", "lactic acid", "mandelic acid"}
    if len(exfoliants.intersection(seen)) > 1:
        cautions.append("More than one exfoliating acid is listed. This does not prove the formula is unsuitable, but avoid stacking additional exfoliants until you know your tolerance.")
    if seen.intersection({"retinol", "retinal"}):
        cautions.append("A retinoid is listed. Introduce gradually, follow the product directions, and use daytime sun protection.")

    return {
        "matched": matched,
        "unknown": unknown,
        "cautions": cautions,
        "ingredient_count": len(supplied),
        "recognised_count": len(matched),
    }
