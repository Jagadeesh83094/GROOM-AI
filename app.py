import os
from datetime import date

import streamlit as st
from sqlalchemy.exc import IntegrityError

import auth
import database as db
from products import SUPPORTED_PLATFORMS, provider_configured, search_products
from location import resolve_india_pincode

from ai_assistant import generate_reply, gemini_configured
from blueprint import build_blueprint
from ingredient_intelligence import analyze_ingredients

st.set_page_config(page_title="GROOM AI | Your personal grooming companion", page_icon="✨", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@500;600;700&display=swap');
:root { --ink:#172b25; --forest:#183d32; --moss:#718879; --paper:#f5f2eb; --card:#fffefa; --line:#e7e1d6; --muted:#777d75; --clay:#b8795d; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; color:var(--ink); }
.stApp { background:var(--paper); }
.block-container { padding-top:1.35rem; padding-bottom:3rem; max-width:1280px; }
[data-testid="stSidebar"] { background:#182f28; border-right:1px solid #29483d; }
[data-testid="stSidebar"] * { color:#f5f2eb; }
[data-testid="stSidebar"] [data-testid="stRadio"] label { padding:.45rem .6rem; border-radius:9px; }
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background:#29483d; }
.hero { background:linear-gradient(115deg,#142e27 0%,#244c3d 64%,#718879 100%); padding:2.7rem 2.8rem; border-radius:5px 28px 5px 28px; color:#fff; margin-bottom:1.5rem; box-shadow:0 14px 34px rgba(24,61,50,.10); }
.hero h1 { font-family:'Playfair Display',serif; font-size:clamp(2.25rem,4vw,3.45rem); line-height:1.08; margin:.65rem 0 .8rem; color:#fff; font-weight:500; }
.hero p { color:#e3e9e1; font-size:1.02rem; max-width:650px; margin:0; line-height:1.7; }
.eyebrow { text-transform:uppercase; letter-spacing:.2em; font-size:.68rem; color:#c9d8c9; font-weight:700; }
.section-kicker { color:var(--clay); text-transform:uppercase; letter-spacing:.16em; font-size:.68rem; font-weight:700; margin-bottom:.35rem; }
.editorial-title { font-family:'Playfair Display',serif; font-weight:500; color:var(--forest); }
.panel { background:var(--card); padding:1.35rem; border:1px solid var(--line); border-radius:18px; min-height:150px; }
.feature-card { background:var(--card); border:1px solid var(--line); border-radius:18px; padding:1.3rem; min-height:185px; }
.feature-card h3 { font-family:'Playfair Display',serif; color:var(--forest); font-size:1.35rem; margin:.35rem 0; }
.feature-card p { color:var(--muted); font-size:.92rem; line-height:1.6; }
.soft-rule { border:0; border-top:1px solid var(--line); margin:1.4rem 0; }
div[data-testid="stMetric"] { background:var(--card); border:1px solid var(--line); padding:15px; border-radius:14px; }
div[data-testid="stMetric"] label { color:var(--muted); }
.stButton button, .stFormSubmitButton button { border-radius:12px; min-height:2.65rem; }
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primary"] { background:var(--forest); border-color:var(--forest); }
h1,h2,h3 { color:var(--forest); }
[data-testid="stExpander"] { background:var(--card); border:1px solid var(--line); border-radius:14px; }
small, .stCaption { color:var(--muted); }
</style>
""", unsafe_allow_html=True)

def get_secret(name, default=""):
    value = os.getenv(name, "")
    if value:
        return value
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default

try:
    db.init_db()
except Exception as exc:
    st.error("GROOM AI could not connect to its database.")
    st.caption("For local development, the app creates groom_ai.db automatically. For deployment, configure DATABASE_URL with a PostgreSQL connection string.")
    st.code(type(exc).__name__)
    st.stop()

def live_product_search(query, platforms, lat, lon, pincode):
    return search_products(query, platforms, lat, lon, pincode)

live_product_search = st.cache_data(ttl=300, show_spinner=False)(live_product_search)
resolve_india_pincode = st.cache_data(ttl=86400, show_spinner=False)(resolve_india_pincode)

def render_auth():
    st.markdown("""
    <div class="hero">
      <div class="eyebrow">YOUR STYLE. YOUR BEAUTY. YOUR AI.</div>
      <h1>Welcome to GROOM AI.</h1>
      <p>Your personal space for skincare, haircare and everyday grooming.</p>
    </div>
    """, unsafe_allow_html=True)
    login_tab, signup_tab = st.tabs(["Log in", "Create account"])
    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email address", key="login_email").strip().lower()
            password = st.text_input("Password", type="password", key="login_password")
            submitted = st.form_submit_button("Log in", type="primary", use_container_width=True)
        if submitted:
            user = db.find_user(email)
            if user and auth.verify_password(password, user["password_hash"]):
                st.session_state.user_id = user["id"]
                st.session_state.user_email = user["email"]
                st.rerun()
            st.error("Email or password is incorrect.")
    with signup_tab:
        with st.form("signup_form"):
            email = st.text_input("Email address", key="signup_email").strip().lower()
            password = st.text_input("Create password", type="password", key="signup_password")
            confirm = st.text_input("Confirm password", type="password", key="signup_confirm")
            submitted = st.form_submit_button("Create my account", type="primary", use_container_width=True)
        if submitted:
            error = auth.validate_credentials(email, password)
            if error:
                st.error(error)
            elif password != confirm:
                st.error("The passwords do not match.")
            else:
                try:
                    user_id = db.create_user(email, auth.hash_password(password))
                    st.session_state.user_id = user_id
                    st.session_state.user_email = email
                    st.success("Account created.")
                    st.rerun()
                except IntegrityError:
                    st.error("An account with this email already exists.")
                except Exception:
                    st.error("We couldn't create the account right now. Please try again.")
    st.caption("Use an email address you control. Passwords are stored as salted hashes, never as plain text.")
    st.caption("GROOM AI is an early product. Avoid entering highly sensitive personal or medical information.")

if "user_id" not in st.session_state:
    render_auth()
    st.stop()

user = db.find_user_by_id(st.session_state.user_id)
if not user:
    st.session_state.pop("user_id", None)
    st.session_state.pop("user_email", None)
    st.rerun()

user_id = user["id"]
profile = db.load_profile(user_id)
profile_for_ai = {"name":profile["name"] or "User", "audience":profile["audience"], "skin_type":profile["skin_type"], "skin_concerns":profile["skin_concerns"], "hair_type":profile["hair_type"], "hair_concern":profile["hair_concern"], "budget":profile["budget"]}

pages = ["Home", "My Grooming Blueprint", "Ingredient & Product Check", "My Profile", "Skincare Studio", "Hair & Style Studio", "AI Assistant", "My Routine", "Product Finder", "Saved Products"]
with st.sidebar:
    st.markdown("<div style='padding:.6rem 0 1rem'><div style='font-family:Playfair Display,serif;font-size:1.8rem;letter-spacing:.02em;color:#fff'>GROOM <span style='color:#c9a58b'>AI</span></div><div style='font-size:.62rem;letter-spacing:.19em;color:#c6d5c8'>THE PERSONAL GROOMING EDIT</div></div>", unsafe_allow_html=True)
    page = st.radio("YOUR SPACE", pages, label_visibility="visible")
    page = st.session_state.pop("home_navigation", page)
    st.divider()
    st.caption(f"Signed in as {user['email']}")
    if st.button("Log out", use_container_width=True):
        st.session_state.clear()
        st.rerun()
    st.caption("Your profile, routine, saved products and chat are linked to your account.")

if page == "Home":
    first_name = profile["name"].strip() if profile["name"] else "there"
    profile_fields = [profile["skin_type"] != "Not sure", bool(profile["skin_concerns"]), profile["hair_type"] != "Not sure", profile["hair_concern"] != "No specific concern", bool(profile.get("pincode"))]
    profile_score = round(sum(profile_fields) / len(profile_fields) * 100)
    today_tasks = ["Morning: cleanse or rinse gently", "Morning: moisturise", "Morning: apply broad-spectrum sunscreen", "Evening: cleanse", "Evening: moisturise", "Hair: follow my chosen wash / care routine"]
    today_done = db.get_routine(user_id, date.today())
    completed_count = sum(1 for task in today_tasks if today_done.get(task, False))
    st.markdown("""
    <div class="hero">
      <div class="eyebrow">THE PERSONAL GROOMING EDIT · INDIA</div>
      <h1>A more considered<br>approach to you.</h1>
      <p>Your skin, hair and personal style deserve more than guesswork. Build a considered routine, discover products that fit your life, and make progress one day at a time.</p>
    </div>
    """, unsafe_allow_html=True)
    st.markdown(f"<div class='section-kicker'>YOUR DASHBOARD</div><h2 class='editorial-title' style='margin-top:0'>Good to see you, {first_name}.</h2><p style='color:#777d75'>A little consistency goes a long way. Here's where your grooming journey stands today.</p>", unsafe_allow_html=True)
    m1, m2, m3 = st.columns(3)
    m1.metric("Profile completion", f"{profile_score}%")
    m2.metric("Today's habits", f"{completed_count} / {len(today_tasks)}")
    m3.metric("Your product budget", profile["budget"])
    st.markdown("<hr class='soft-rule'>", unsafe_allow_html=True)
    st.markdown("<div class='section-kicker'>YOUR GROOMING WORLD</div><h2 class='editorial-title'>Explore your essentials</h2>", unsafe_allow_html=True)
    a, b = st.columns(2)
    with a:
        st.markdown("<div class='feature-card'><div class='section-kicker'>01 · SKIN</div><h3>Skincare, made personal.</h3><p>Build a thoughtful approach around your skin type, concerns and everyday environment.</p></div>", unsafe_allow_html=True)
        if st.button("Explore skincare →", key="home_skin", use_container_width=True):
            st.session_state.home_navigation = "Skincare Studio"
            st.rerun()
    with b:
        st.markdown("<div class='feature-card'><div class='section-kicker'>02 · HAIR & STYLE</div><h3>Your texture. Your signature.</h3><p>Understand your hair needs and create a care approach that feels effortless to maintain.</p></div>", unsafe_allow_html=True)
        if st.button("Explore hair & style →", key="home_hair", use_container_width=True):
            st.session_state.home_navigation = "Hair & Style Studio"
            st.rerun()
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("<div class='feature-card'><div class='section-kicker'>03 · DISCOVERY</div><h3>Find your next essential.</h3><p>Explore live listings from supported Indian marketplaces. Check the details before you buy.</p></div>", unsafe_allow_html=True)
        if st.button("Discover products →", key="home_products", use_container_width=True):
            st.session_state.home_navigation = "Product Finder"
            st.rerun()
    with c2:
        st.markdown("<div class='feature-card'><div class='section-kicker'>04 · CONSISTENCY</div><h3>Small habits. Real progress.</h3><p>Keep your daily routine visible and build a rhythm that works for you.</p></div>", unsafe_allow_html=True)
        if st.button("View my routine →", key="home_routine", use_container_width=True):
            st.session_state.home_navigation = "My Routine"
            st.rerun()
    if profile_score < 100:
        st.info("Your profile is the foundation of a more relevant grooming experience. Add your skin, hair and shopping details to make the next steps more personal.")
        if st.button("Complete my profile", type="primary"):
            st.session_state.home_navigation = "My Profile"
            st.rerun()
    st.caption("GROOM AI is an evolving grooming companion. Guidance is educational, not medical advice; product listings and prices can change.")


elif page == "My Grooming Blueprint":
    st.markdown('<div class="section-kicker">YOUR PERSONAL PLAN</div><h1 class="editorial-title">My Grooming Blueprint</h1>', unsafe_allow_html=True)
    st.write("One considered plan for skin, hair, beard and body care, and the everyday details that bring it together.")
    snapshot = {
        "skin_type": profile.get("skin_type", "Not sure"),
        "skin_concerns": sorted(profile.get("skin_concerns") or []),
        "hair_type": profile.get("hair_type", "Not sure"),
        "hair_concern": profile.get("hair_concern", "No specific concern"),
        "budget": profile.get("budget", "Under ₹500"),
        "pincode": profile.get("pincode", "")
    }
    stored = db.get_grooming_blueprint(user_id)
    if not stored or stored["profile_snapshot"] != snapshot:
        blueprint = build_blueprint(profile)
        db.save_grooming_blueprint(user_id, snapshot, blueprint)
    else:
        blueprint = stored["blueprint"]
    top_a, top_b = st.columns([3, 1])
    with top_a:
        st.caption(f"Built around {profile['skin_type']} skin, {profile['hair_type']} hair and a {profile['budget']} product budget.")
    with top_b:
        if st.button("Refresh my plan", use_container_width=True):
            blueprint = build_blueprint(profile)
            db.save_grooming_blueprint(user_id, snapshot, blueprint)
            st.rerun()
    if blueprint["profile_gaps"]:
        st.info("Make this plan more relevant: add your " + ", ".join(blueprint["profile_gaps"]) + " in My Profile.")
        if st.button("Update my profile", key="blueprint_profile"):
            st.session_state.home_navigation = "My Profile"
            st.rerun()
    st.markdown("<hr class='soft-rule'>", unsafe_allow_html=True)
    for section in blueprint["sections"]:
        with st.container(border=True):
            st.markdown(f"### {section['title']}")
            st.caption(section["subtitle"])
            morning, evening = st.columns(2)
            with morning:
                st.markdown("**Morning**")
                for step in section["morning"]:
                    st.markdown(f"- {step}")
            with evening:
                st.markdown("**Evening / daily care**")
                for step in section["evening"]:
                    st.markdown(f"- {step}")
            st.info(section["guidance"])
    st.markdown("<hr class='soft-rule'>", unsafe_allow_html=True)
    st.markdown("### Your weekly reset")
    for habit in blueprint["weekly_habits"]:
        st.markdown(f"- {habit}")
    st.markdown("### Shopping priorities")
    st.caption(f"Keep your current budget in mind: {blueprint['budget']}. These are categories to prioritise, not paid endorsements or specific product recommendations.")
    for name, detail in blueprint["shopping_priorities"]:
        st.markdown(f"**{name}** — {detail}")
    st.caption(blueprint["disclaimer"])

elif page == "My Profile":
    st.title("Your grooming profile")
    st.write("These preferences help tailor general grooming guidance and product discovery.")
    with st.form("profile_form"):
        name = st.text_input("What should we call you?", value=profile["name"], max_chars=60)
        audience_options = ["Woman", "Man", "Non-binary", "Prefer not to say"]
        audience = st.selectbox("Profile", audience_options, index=audience_options.index(profile["audience"]) if profile["audience"] in audience_options else 3)
        st.markdown("#### Skin")
        skin_options = ["Not sure", "Normal", "Dry", "Oily", "Combination", "Sensitive"]
        skin_type = st.selectbox("Skin type", skin_options, index=skin_options.index(profile["skin_type"]) if profile["skin_type"] in skin_options else 0)
        concern_options = ["Dryness", "Oiliness", "Dullness", "Uneven tone", "Occasional breakouts", "Sensitivity"]
        skin_concerns = st.multiselect("Main skin concerns", concern_options, default=[x for x in profile["skin_concerns"] if x in concern_options])
        st.markdown("#### Hair")
        hair_options = ["Straight", "Wavy", "Curly", "Coily", "Not sure"]
        hair_type = st.selectbox("Hair type", hair_options, index=hair_options.index(profile["hair_type"]) if profile["hair_type"] in hair_options else 4)
        hair_concern_options = ["No specific concern", "Dryness", "Frizz", "Dandruff", "Hair fall", "Styling"]
        hair_concern = st.selectbox("Main hair concern", hair_concern_options, index=hair_concern_options.index(profile["hair_concern"]) if profile["hair_concern"] in hair_concern_options else 0)
        budget_options = ["Under ₹500", "₹500–₹1,500", "Above ₹1,500"]
        budget = st.selectbox("Typical product budget", budget_options, index=budget_options.index(profile["budget"]) if profile["budget"] in budget_options else 0)
        pincode = st.text_input("Shopping PIN code (India)", value=profile.get("pincode", ""), max_chars=6, help="Shared with the location lookup and product provider when you search.")
        saved = st.form_submit_button("Save profile", type="primary", use_container_width=True)
    if saved:
        if pincode.strip() and (len(pincode.strip()) != 6 or not pincode.strip().isdigit()):
            st.error("Enter a valid 6-digit Indian PIN code, or leave it blank.")
        else:
            db.save_profile(user_id, {"name":name, "audience":audience, "skin_type":skin_type, "skin_concerns":skin_concerns, "hair_type":hair_type, "hair_concern":hair_concern, "budget":budget, "pincode":pincode.strip()})
            st.success("Your profile has been saved.")
            st.rerun()

elif page == "Skincare Studio":
    st.title("🫧 Skincare Studio")
    st.write(f"**Your profile:** {profile['skin_type']} skin · {', '.join(profile['skin_concerns']) or 'No concerns selected'}")
    left, right = st.columns(2)
    with left:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.subheader("☀️ Morning")
        st.markdown("1. Gentle cleanser (or rinse if cleansing dries your skin).  \n2. Comfortable, non-irritating moisturiser.  \n3. Broad-spectrum SPF 30+ sunscreen; reapply as directed.")
        st.markdown("</div>", unsafe_allow_html=True)
    with right:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.subheader("🌙 Evening")
        st.markdown("1. Gently remove sunscreen and makeup.  \n2. Use a gentle cleanser.  \n3. Apply moisturiser.")
        st.markdown("</div>", unsafe_allow_html=True)
    st.warning("General cosmetic guidance only, not a diagnosis. Patch-test new products and seek professional advice for persistent or severe symptoms.")

elif page == "Hair & Style Studio":
    st.title("💇 Hair & Style Studio")
    st.write(f"**Your profile:** {profile['hair_type']} hair · Main concern: {profile['hair_concern']}")
    st.subheader("Simple haircare habits")
    st.markdown("""
    - Choose shampoo based on your scalp needs and wash frequency.
    - Apply conditioner mainly to the lengths and ends if they feel dry.
    - Avoid excessive heat and tight hairstyles that pull on the hair.
    - Detangle gently, especially when hair is wet.
    - If hair loss is sudden, patchy or persistent, consult a dermatologist.
    """)
    st.subheader("Style inspiration")
    st.write("Collect reference photos of cuts and styles you like, then discuss texture, maintenance and suitability with a stylist.")

elif page == "AI Assistant":
    st.title("✨ GROOM AI Assistant")
    st.write("Ask about everyday skincare, haircare and grooming. Your saved profile is included as context.")
    history = db.get_chat_history(user_id)
    for item in history:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])
    prompt = st.chat_input("Ask a grooming question…")
    if prompt:
        db.add_chat_message(user_id, "user", prompt)
        messages = db.get_chat_history(user_id)
        api_key = get_secret("GEMINI_API_KEY")
        if api_key:
            reply = generate_reply(
                messages=messages,
                profile=profile_for_ai,
                api_key=api_key,
                model=get_secret("GEMINI_MODEL", "gemini-3.8-flash"),
            )
        else:
            reply = ("I'm currently in demo mode, so this is general guidance rather than a live AI response. "
                     "Configure GEMINI_API_KEY using a Google AI Studio Free Tier project to enable personalised AI. "
                     "Do not link Cloud Billing or enable a paid tier.")
        db.add_chat_message(user_id, "assistant", reply)
        st.rerun()
    if not gemini_configured(get_secret("GEMINI_API_KEY")):
        st.caption("Demo mode: add GEMINI_API_KEY from a Google AI Studio Free Tier project to enable live AI. Paid billing is not required.")

elif page == "My Routine":
    st.title("📅 My Routine")
    st.write("Your daily checklist is saved to your account.")
    tasks = ["Morning: cleanse or rinse gently", "Morning: moisturise", "Morning: apply broad-spectrum sunscreen", "Evening: cleanse", "Evening: moisturise", "Hair: follow my chosen wash / care routine"]
    today = date.today()
    completed = db.get_routine(user_id, today)
    for index, task in enumerate(tasks):
        value = st.checkbox(task, value=completed.get(task, False), key=f"routine_{today}_{index}")
        if value != completed.get(task, False):
            db.set_routine_task(user_id, today, task, value)
    completed_now = db.get_routine(user_id, today)
    count = sum(1 for task in tasks if completed_now.get(task, False))
    st.progress(count / len(tasks))
    st.caption(f"{count} of {len(tasks)} habits completed today. Your progress is stored by date.")

elif page == "Product Finder":
    st.title("🛍️ Product Finder")
    st.write("Search real product listings from supported Indian marketplaces. Prices and availability can change.")
    if not profile.get("pincode"):
        st.info("Add your 6-digit shopping PIN code under My Profile to improve location-aware results. Without it, the app uses a Hyderabad city-centre reference point.")
    if not provider_configured():
        st.warning("Live product search is ready in the app, but the provider key has not been configured yet.")
        st.markdown("Create a QuickCommerceAPI account, obtain an API key, then add QUICKCOMMERCE_API_KEY to Streamlit secrets. Never put it in GitHub or in chat.")
        st.markdown("[Provider documentation](https://quickcommerceapi.com/docs) · [Pricing](https://www.quickcommerceapi.com/pricing)")
    with st.form("product_search_form"):
        query = st.text_input("What product are you looking for?", placeholder="e.g. niacinamide serum, gentle cleanser, anti-frizz shampoo")
        platforms = st.multiselect("Search on", SUPPORTED_PLATFORMS, default=["Nykaa", "Amazon"])
        submitted = st.form_submit_button("Search live products", type="primary", use_container_width=True)
    if submitted:
        if len(query.strip()) < 2:
            st.warning("Enter at least two characters to search.")
        elif not platforms:
            st.warning("Select at least one marketplace.")
        else:
            pincode = profile.get("pincode", "").strip()
            if pincode:
                with st.spinner("Finding the approximate shopping area for your PIN code…"):
                    location_result = resolve_india_pincode(pincode)
                if not location_result.get("ok"):
                    st.error(location_result.get("error", "Could not resolve the PIN code."))
                else:
                    lat, lon = location_result["lat"], location_result["lon"]
                    location_label = f"PIN {pincode} · {location_result.get('label', 'India')}"
            else:
                lat = float(get_secret("PRODUCT_LAT", "17.3850"))
                lon = float(get_secret("PRODUCT_LON", "78.4867"))
                location_label = "Hyderabad city-centre reference"
                location_result = {"ok": True}
            if location_result.get("ok"):
                with st.spinner("Checking current marketplace listings…"):
                    result = live_product_search(query.strip(), platforms, lat, lon, pincode)
                st.session_state.product_search_result = result
                st.session_state.product_search_query = query.strip()
                st.session_state.product_search_location = location_label
    result = st.session_state.get("product_search_result")
    if result:
        if not result.get("ok"):
            st.error(result.get("error", "Product search failed."))
        else:
            products = result.get("products", [])
            if result.get("failed_platforms"):
                st.caption("Some marketplaces did not respond: " + ", ".join(result["failed_platforms"]))
            st.caption(f"Live results for “{st.session_state.get('product_search_query', '')}” · {st.session_state.get('product_search_location', 'Configured location')} · Results are cached for 5 minutes to reduce unnecessary API charges.")
            if result.get("credits_remaining") is not None:
                st.caption(f"Free trial credits remaining: {result['credits_remaining']}")
            if result.get("credits_spent_max") is not None:
                st.caption(f"Maximum credits used by this search: {result['credits_spent_max']} (one per successful marketplace response).")
            if not products:
                st.info("No listings were returned. Try a broader product name or another marketplace.")
            for index, product in enumerate(products):
                with st.container(border=True):
                    image_col, detail_col, action_col = st.columns([1, 4, 1])
                    with image_col:
                        if product.get("image", "").startswith("https://"):
                            st.image(product["image"], use_container_width=True)
                    with detail_col:
                        st.markdown(f"**{product['name']}**")
                        if product.get("brand"):
                            st.caption(product["brand"])
                        price = product.get("price")
                        mrp = product.get("mrp")
                        if price is not None:
                            price_text = f"₹{price}"
                            if mrp and float(mrp) > float(price):
                                price_text += f"  ·  ~~₹{mrp}~~"
                            st.markdown(price_text)
                        status = "In stock" if product.get("available") is True else ("Unavailable" if product.get("available") is False else "Stock status not supplied")
                        st.caption(f"{product['platform']} · {status}" + (f" · {product['quantity']}" if product.get("quantity") else ""))
                        if product.get("rating") is not None:
                            st.caption(f"Rating: {product['rating']}" + (f" ({product['rating_count']} ratings)" if product.get("rating_count") else ""))
                        if product.get("url", "").startswith("https://"):
                            st.markdown(f"[View listing on {product['platform']}]({product['url']})")
                    with action_col:
                        if st.button("Save", key=f"save_product_{index}_{product['platform']}_{product['id']}"):
                            db.save_product(user_id, product)
                            st.success("Saved")
            st.caption("Listings are supplied by a third-party data provider. Confirm final price, seller, ingredients and availability on the retailer's page before purchase.")

elif page == "Ingredient & Product Check":
    st.markdown('<div class="section-kicker">PRODUCT INTELLIGENCE</div><h1 class="editorial-title">Ingredient & Product Check</h1>', unsafe_allow_html=True)
    st.write("Understand what a product's listed ingredients generally do, and spot a few things worth checking against your grooming profile.")
    st.info("This checker only interprets ingredient names you provide. It does not fetch or verify a retailer's ingredient list, assess concentrations, or certify that a product is safe or suitable.")
    with st.form("ingredient_check_form"):
        product_name = st.text_input("Product name (optional)", placeholder="e.g. Daily Hydrating Moisturiser")
        ingredients_text = st.text_area(
            "Paste the ingredient list",
            placeholder="Aqua, Glycerin, Niacinamide, Ceramide NP, ...",
            height=150,
            help="Copy the full ingredient list from the product packaging or retailer page. Separate ingredients with commas or new lines."
        )
        submitted = st.form_submit_button("Check ingredients", type="primary", use_container_width=True)
    if submitted:
        if len(ingredients_text.strip()) < 2:
            st.warning("Paste the ingredient list first.")
        else:
            st.session_state.ingredient_check_result = analyze_ingredients(ingredients_text, profile)
            st.session_state.ingredient_check_name = product_name.strip()
    analysis = st.session_state.get("ingredient_check_result")
    if analysis:
        if st.session_state.get("ingredient_check_name"):
            st.subheader(st.session_state["ingredient_check_name"])
        metric_a, metric_b = st.columns(2)
        metric_a.metric("Ingredients recognised", f"{analysis['recognised_count']} / {analysis['ingredient_count']}")
        metric_b.metric("Not yet recognised", len(analysis["unknown"]))
        st.markdown("### What the recognised ingredients generally do")
        if analysis["matched"]:
            for item in analysis["matched"]:
                st.markdown(f"**{item['name'].title()}** · {item['category']}")
                st.caption(item["explanation"])
        else:
            st.caption("No ingredients from the current reference list were recognised.")
        st.markdown("### Things to check")
        if analysis["cautions"]:
            for note in analysis["cautions"]:
                st.warning(note)
        else:
            st.success("No specific caution was triggered by the limited rules in this checker. This is not a safety or suitability guarantee.")
        if analysis["unknown"]:
            with st.expander(f"Ingredients not yet recognised ({len(analysis['unknown'])})"):
                st.write(", ".join(analysis["unknown"]))
                st.caption("They are shown as unknown rather than guessed. The ingredient reference list can be expanded over time.")
        st.caption("Profile context: " + profile["skin_type"] + " skin · " + (", ".join(profile["skin_concerns"]) or "no skin concerns selected") + ". Patch-test new products and stop use if irritation occurs. For persistent or severe symptoms, seek professional advice.")
    st.markdown("### How to use it")
    st.markdown("- Search for a product in Product Finder or open its retailer listing.\n- Copy the complete ingredient list from the packaging or listing.\n- Paste it above to get a plain-language explanation.\n- Compare the explanation with your own experience and the product's directions.")

elif page == "Saved Products":
    st.title("⭐ Saved Products")
    products = db.get_saved_products(user_id)
    if not products:
        st.info("You haven't saved any products yet. Search live listings in Product Finder.")
    for product in products:
        with st.container(border=True):
            col1, col2 = st.columns([5, 1])
            with col1:
                st.markdown(f"**{product['name']}**")
                st.caption(f"{product.get('brand') or ''} · {product.get('platform') or 'Marketplace'}")
                if product.get("price"):
                    st.write(f"Saved price: ₹{product['price']} (may have changed)")
                if product.get("product_url", "").startswith("https://"):
                    st.markdown(f"[Open retailer listing]({product['product_url']})")
            with col2:
                if st.button("Remove", key=f"remove_saved_{product['id']}"):
                    db.remove_saved_product(user_id, product["id"])
                    st.rerun()

st.divider()
st.caption("GROOM AI provides general grooming information, not medical advice. Product data is supplied by a third party and may change.")
