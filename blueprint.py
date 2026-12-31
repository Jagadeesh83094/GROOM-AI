"""Deterministic, profile-based grooming blueprint. No paid AI/API dependency."""
from datetime import date


def build_blueprint(profile):
    skin_type = profile.get("skin_type", "Not sure")
    skin_concerns = profile.get("skin_concerns") or []
    hair_type = profile.get("hair_type", "Not sure")
    hair_concern = profile.get("hair_concern", "No specific concern")
    budget = profile.get("budget", "Under ₹500")

    if skin_type == "Dry":
        skin_note = "Prioritise a comfortable, fragrance-free moisturiser; avoid very hot water and over-cleansing."
        moisturiser = "Use a moisturiser that feels comfortable and helps reduce tightness; cream textures may suit you."
    elif skin_type == "Oily":
        skin_note = "Choose lightweight textures. Do not scrub or repeatedly wash to remove oil."
        moisturiser = "Use a light moisturiser even if your skin feels oily."
    elif skin_type == "Combination":
        skin_note = "Keep the routine balanced; use lighter layers where you get oily and add moisturiser to drier areas."
        moisturiser = "Choose a light, comfortable moisturiser and adjust the amount by area."
    elif skin_type == "Sensitive":
        skin_note = "Keep the routine minimal, favour fragrance-free products, and introduce only one new product at a time."
        moisturiser = "Choose a simple fragrance-free moisturiser and patch-test before regular use."
    else:
        skin_note = "Keep the routine simple and observe how your skin responds before adding extra products."
        moisturiser = "Choose a comfortable moisturiser that suits how your skin feels."

    if "Dryness" in skin_concerns:
        skin_note += " Since dryness is a concern, avoid harsh cleansers and frequent exfoliation."
    if "Sensitivity" in skin_concerns:
        skin_note += " If a product stings or causes persistent irritation, stop using it."
    if "Uneven tone" in skin_concerns or "Dullness" in skin_concerns:
        skin_note += " Consistent sun protection is a sensible foundation; avoid aggressive quick-fix treatments."

    if hair_concern == "Dandruff":
        hair_note = "Wash the scalp regularly according to its oiliness and follow product directions. If flaking is persistent or severe, seek advice from a dermatologist."
    elif hair_concern == "Hair fall":
        hair_note = "Handle hair gently and avoid tight styles or excessive heat. Sudden, patchy or persistent hair loss deserves a dermatologist's assessment."
    elif hair_concern == "Frizz":
        hair_note = "Condition the lengths, detangle gently, and reduce rough towel-drying and excessive heat."
    elif hair_concern == "Dryness":
        hair_note = "Use conditioner on lengths and ends, and avoid washing with very hot water."
    elif hair_concern == "Styling":
        hair_note = "Choose a low-maintenance style that works with your natural texture; limit high heat and tight pulling."
    else:
        hair_note = "Choose wash frequency based on scalp oiliness and activity. Focus shampoo on the scalp and conditioner on lengths."

    if hair_type in ("Curly", "Coily"):
        hair_note += " Detangle gently in sections and avoid brushing aggressively when dry."
    elif hair_type == "Wavy":
        hair_note += " Use a light conditioner and avoid heavy products if they weigh your waves down."
    elif hair_type == "Straight":
        hair_note += " Keep conditioner mainly on the mid-lengths and ends if roots get oily."

    sections = [
        {"title":"Skin", "subtitle":f"{skin_type} skin · {', '.join(skin_concerns) if skin_concerns else 'No concern selected'}",
         "morning":["Cleanse gently, or rinse with water if cleansing leaves your skin feeling tight.", moisturiser,
                    "Apply broad-spectrum SPF 30 or higher to exposed skin. Reapply as directed, especially outdoors."],
         "evening":["Gently remove sunscreen, makeup and the day's buildup.", "Use a mild cleanser without scrubbing.", "Apply your comfortable moisturiser."],
         "guidance":skin_note},
        {"title":"Hair & scalp", "subtitle":f"{hair_type} hair · {hair_concern}",
         "morning":["Refresh and style gently; avoid unnecessary heat.", "Use a wide-tooth comb or suitable detangling method if needed."],
         "evening":["Keep the scalp clean with a wash schedule that suits its oiliness and your activity.", "Condition lengths and ends when washing; rinse thoroughly.", "Dry gently and avoid sleeping with hair tightly pulled back."],
         "guidance":hair_note},
        {"title":"Beard & body care", "subtitle":"Flexible essentials · adapt to your preferences",
         "morning":["Shower as needed after sweating; use a gentle body cleanser.", "Apply body moisturiser to areas that feel dry.", "Use deodorant if you prefer; apply to clean, dry skin."],
         "evening":["If you keep facial hair, clean it gently and keep tools clean.", "If you shave or trim, avoid rushing and use a method that does not irritate your skin.", "Keep nails clean and comfortably trimmed."],
         "guidance":"These steps are optional and should reflect your grooming preferences. No particular beard style or body-care product is assumed."},
        {"title":"Personal style & finishing touches", "subtitle":"A repeatable, low-effort personal standard",
         "morning":["Choose a hairstyle that works with your natural texture and the time you have.", "Use clean, comfortable clothes suited to the day's weather and activity.", "Keep oral hygiene consistent with brushing twice daily and cleaning between teeth."],
         "evening":["Clean styling tools regularly and let damp items dry fully.", "Set out the basics you need for the next morning."],
         "guidance":"Start with comfort, cleanliness and consistency. Add styling products only when they solve a real need."}
    ]
    shopping = [
        ("Daily sun protection", "Broad-spectrum SPF 30+ sunscreen for exposed skin."),
        ("A gentle cleanser", "A cleanser that does not leave your skin feeling stripped."),
        ("A comfortable moisturiser", moisturiser),
        ("A suitable shampoo", "Choose based on scalp needs and wash frequency."),
        ("A conditioner", "Focus on lengths and ends when your hair needs it.")
    ]
    missing = []
    if skin_type == "Not sure":
        missing.append("skin type")
    if hair_type == "Not sure":
        missing.append("hair type")
    if not profile.get("pincode"):
        missing.append("shopping PIN code for more relevant local product discovery")
    return {
        "title":"Your personal grooming blueprint", "generated_on":date.today().isoformat(),
        "budget":budget, "sections":sections,
        "weekly_habits":["Wash or refresh pillowcases and towels regularly.", "Clean combs, brushes, razors and other reusable grooming tools.", "Review which products felt comfortable; avoid introducing several new products at once.", "Check product expiry dates and replace items when appropriate."],
        "shopping_priorities":shopping, "profile_gaps":missing,
        "disclaimer":"This is general cosmetic and grooming guidance, not a medical diagnosis or treatment plan. Stop products that cause irritation and seek professional advice for severe, sudden or persistent symptoms."
    }
