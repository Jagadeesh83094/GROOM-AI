"""Explainable cosmetic ingredient reference and matching engine.

This module interprets ingredient names supplied by the user. It does not verify
a product label, concentrations, formulation, safety, or medical suitability.
Descriptions are general cosmetic functions, not product-level conclusions.
"""

import re

# Canonical INCI/common names -> broad cosmetic function and plain-language note.
INGREDIENTS = {
    "water": ("Solvent", "The main solvent in many water-based cosmetic formulas."),
    "glycerin": ("Humectant", "Helps attract water to the outer skin layer."),
    "hyaluronic acid": ("Humectant", "Helps the formula hold water and support skin hydration."),
    "sodium hyaluronate": ("Humectant", "A salt form of hyaluronic acid commonly used for hydration."),
    "ceramide np": ("Skin-conditioning lipid", "A skin-identical lipid used to support the skin barrier."),
    "ceramide ap": ("Skin-conditioning lipid", "A skin-identical lipid used to support the skin barrier."),
    "ceramide eop": ("Skin-conditioning lipid", "A skin-identical lipid used to support the skin barrier."),
    "panthenol": ("Skin-conditioning agent", "Helps condition skin and hair."),
    "allantoin": ("Skin-conditioning agent", "Used to condition and soothe the feel of skin."),
    "petrolatum": ("Occlusive", "Helps reduce water loss from the skin."),
    "dimethicone": ("Skin-conditioning agent", "A silicone that can reduce friction and soften the feel of a formula."),
    "dimethicone crosspolymer": ("Texture / skin-conditioning agent", "A silicone polymer used to improve slip and formula texture."),
    "cyclopentasiloxane": ("Emollient / solvent", "A volatile silicone used to improve spread and slip."),
    "ppg-18/18 dimethicone": ("Emulsifier / skin-conditioning agent", "A silicone-based ingredient used to help blend and condition a formula."),
    "niacinamide": ("Skin-conditioning ingredient", "Used in formulas targeting uneven-looking tone and barrier support."),
    "zinc oxide": ("UV filter / skin protectant", "A mineral UV filter used in sunscreens."),
    "titanium dioxide": ("UV filter / pigment", "A mineral UV filter and white pigment."),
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
    "betaine": ("Humectant / skin-conditioning agent", "Used to help condition skin and support a comfortable skin feel."),
    "pentylene glycol": ("Humectant / solvent", "Helps attract water and can also support the preservation system."),
    "xylitylglucoside": ("Humectant", "A sugar-derived humectant used in hydration-focused formulas."),
    "anhydroxylitol": ("Humectant", "A sugar-derived ingredient used in moisturising ingredient blends."),
    "xylitol": ("Humectant", "A sugar alcohol used in some moisturising ingredient blends."),
    "copper gluconate": ("Skin-conditioning ingredient", "A copper salt used in some skin-conditioning cosmetic formulas."),
    "zinc gluconate": ("Skin-conditioning ingredient", "A zinc salt used in some skin-conditioning cosmetic formulas."),
    "magnesium aspartate": ("Skin-conditioning ingredient", "A magnesium salt used in some skin-conditioning cosmetic formulas."),
    "magnesium sulfate": ("Viscosity / formula aid", "A mineral salt used to adjust formula texture and stability."),
    "magnesium sulfate heptahydrate": ("Viscosity / formula aid", "A hydrated form of magnesium sulfate used as a formula aid."),
    "phenoxyethanol": ("Preservative", "A preservative used to help protect a cosmetic formula from microbial growth."),
    "hydroxyethyl acrylate/sodium acryloyldimethyl taurate copolymer": ("Thickener / stabiliser", "A polymer used to create gel texture and help stabilise emulsions."),
    "carbomer": ("Thickener / gel former", "A polymer used to thicken and create gel textures."),
    "cetearyl alcohol": ("Fatty alcohol / emollient", "A fatty alcohol that helps soften and thicken formulas; it is not the same as drying alcohol."),
    "cetyl alcohol": ("Fatty alcohol / emollient", "A fatty alcohol that helps soften and thicken formulas; it is not the same as drying alcohol."),
    "stearyl alcohol": ("Fatty alcohol / emollient", "A fatty alcohol that helps soften and thicken formulas; it is not the same as drying alcohol."),
}

# Common label variants and synonyms mapped to one canonical ingredient.
ALIASES = {
    "aqua": "water",
    "purified water": "water",
    "deionized water": "water",
    "water/aqua": "water",
    "aqua/water": "water",
    "vitamin b5": "panthenol",
    "d-panthenol": "panthenol",
    "pro-vitamin b5": "panthenol",
    "vitamin e": "tocopherol",
    "tocopheryl acetate": "tocopherol",
    "sodium hyaluronate crosspolymer": "sodium hyaluronate",
    "denatured alcohol": "alcohol denat",
    "alcohol denat.": "alcohol denat",
    "sd alcohol 40": "sd alcohol",
    "fragrance/parfum": "fragrance",
}

CAUTION_INGREDIENTS = {
    "fragrance": "Fragrance is listed. If you know fragrance irritates your skin, consider a fragrance-free alternative.",
    "parfum": "Parfum is listed. If you know fragrance irritates your skin, consider a fragrance-free alternative.",
    "alcohol denat": "Denatured alcohol is listed. If your skin is easily dried or irritated, check how the product feels and consider a gentler alternative.",
    "sd alcohol": "SD alcohol is listed. If your skin is easily dried or irritated, check how the product feels and consider a gentler alternative.",
    "sodium lauryl sulfate": "Sodium lauryl sulfate is listed. If your scalp or skin feels dry after cleansing, consider a milder cleanser.",
}


def _normalise_name(value):
    """Normalise cosmetic label text without discarding meaningful punctuation."""
    return re.sub(r"\s*/\s*", "/", " ".join(value.strip().lower().replace("_", " ").split())).strip(" .")


def _match_ingredient(item):
    """Return the canonical ingredient name, preferring the longest exact/prefix match."""
    alias = ALIASES.get(item)
    if alias:
        return alias
    candidates = sorted(INGREDIENTS, key=len, reverse=True)
    for known in candidates:
        if item == known or item.startswith(known + " ") or item.startswith(known + " ("):
            return known
    return None


def analyze_ingredients(ingredients_text, profile=None):
    """Return transparent ingredient matches and cautious profile-aware notes."""
    profile = profile or {}
    raw_items = [
        item.strip()
        for item in ingredients_text.replace("\n", ",").replace(";", ",").split(",")
    ]
    supplied = [_normalise_name(item) for item in raw_items if item.strip()]
    matched = []
    unknown = []
    seen = set()
    for item in supplied:
        key = _match_ingredient(item)
        if key:
            if key not in seen:
                category, explanation = INGREDIENTS[key]
                matched.append({"name": key, "category": category, "explanation": explanation})
                seen.add(key)
        elif item and item not in unknown:
            unknown.append(item)

    cautions = []
    skin_type = profile.get("skin_type", "Not sure")
    skin_concerns = profile.get("skin_concerns") or []
    for key, note in CAUTION_INGREDIENTS.items():
        if key in seen and (
            skin_type == "Sensitive"
            or "Sensitivity" in skin_concerns
            or (key in ("alcohol denat", "sd alcohol") and skin_type == "Dry")
        ):
            cautions.append(note)

    exfoliants = {"salicylic acid", "glycolic acid", "lactic acid", "mandelic acid"}
    if len(exfoliants.intersection(seen)) > 1:
        cautions.append(
            "More than one exfoliating acid is listed. This does not prove the formula is unsuitable, "
            "but avoid stacking additional exfoliants until you know your tolerance."
        )
    if seen.intersection({"retinol", "retinal"}):
        cautions.append(
            "A retinoid is listed. Introduce gradually, follow the product directions, and use daytime sun protection."
        )

    return {
        "matched": matched,
        "unknown": unknown,
        "cautions": cautions,
        "ingredient_count": len(supplied),
        "recognised_count": len(matched),
    }
