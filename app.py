import os
from datetime import date

import streamlit as st
from sqlalchemy.exc import IntegrityError

import auth
import database as db
from products import SUPPORTED_PLATFORMS, provider_configured, search_products
from location import resolve_india_pincode

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

st.set_page_config(page_title="GROOM AI | Your personal grooming companion", page_icon="✨", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@600;700&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #f7f7f2; }
.block-container { padding-top: 1.7rem; max-width: 1180px; }
.hero { background: linear-gradient(120deg,#102d25 0%,#245b47 58%,#7c9a7d 100%); padding: 2.2rem; border-radius: 24px; color: white; margin-bottom: 1.2rem; }
.hero h1 { font-family: 'Playfair Display',serif; font-size: 2.7rem; margin: 0; color: white; }
.hero p { color: #e6eee7; font-size: 1.05rem; margin-bottom: 0; }
.eyebrow { text-transform: uppercase; letter-spacing: .16em; font-size: .72rem; color: #d7e8d9; font-weight: 700; }
.panel { background: white; padding: 1.25rem; border: 1px solid #e6e8df; border-radius: 18px; }
div[data-testid="stMetric"] { background: white; border: 1px solid #e6e8df; padding: 14px; border-radius: 14px; }
.stButton button { border-radius: 12px; }
h1,h2,h3 { color: #17392c; }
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

pages = ["Home", "My Profile", "Skincare Studio", "Hair & Style Studio", "AI Assistant", "My Routine", "Product Finder", "Saved Products"]
with st.sidebar:
    st.markdown("## ✨ GROOM AI")
    st.caption("YOUR PERSONAL GROOMING COMPANION")
    page = st.radio("Navigate", pages, label_visibility="collapsed")
    st.divider()
    st.caption(f"Signed in as {user['email']}")
    if st.button("Log out", use_container_width=True):
        st.session_state.clear()
        st.rerun()
    st.caption("Your profile, routine, saved products and chat are linked to your account.")

if page == "Home":
    st.markdown("""
    <div class="hero">
      <div class="eyebrow">YOUR STYLE. YOUR BEAUTY. YOUR AI.</div>
      <h1>Feel good in your own skin.</h1>
      <p>A simpler way to build a grooming routine that fits your preferences and budget.</p>
    </div>
    """, unsafe_allow_html=True)
    st.subheader(f"Welcome{', ' + profile['name'] if profile['name'] else ''} 👋")
    st.write("Your grooming space is ready. Complete your profile to make the guidance and product discovery more relevant.")
    col1, col2, col3 = st.columns(3)
    col1.metric("Skin profile", profile["skin_type"])
    col2.metric("Hair profile", profile["hair_type"])
    col3.metric("Product budget", profile["budget"])
    st.info("Your data is saved to the database and will remain available when you sign in again, provided the deployment uses persistent database storage.")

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
        api_key = get_secret("OPENAI_API_KEY")
        if api_key and OpenAI:
            try:
                client = OpenAI(api_key=api_key)
                system = ("You are GROOM AI, a careful general personal-grooming assistant for adults. "
                    "Give practical, non-diagnostic skincare, haircare and styling guidance. "
                    "Do not diagnose diseases, prescribe medicines, promise hair regrowth, or claim certainty from photos. "
                    "For severe, persistent, painful, bleeding or sudden symptoms, recommend a qualified clinician or dermatologist. "
                    "Be budget-conscious for India, explain uncertainty, and ask clarifying questions when needed. "
                    f"User profile: {profile_for_ai}")
                response = client.chat.completions.create(model=get_secret("OPENAI_MODEL", "gpt-4o-mini"), messages=[{"role":"system", "content":system}] + messages, temperature=0.6)
                reply = response.choices[0].message.content
            except Exception as exc:
                reply = f"I couldn't reach the AI service ({type(exc).__name__}). Please check the AI configuration and try again."
        else:
            reply = ("I'm currently in demo mode, so this is general guidance rather than a personalised AI assessment. "
                     "Keep a routine simple: gentle cleanser, comfortable moisturiser and broad-spectrum SPF 30+ during the day. "
                     "Introduce one new product at a time. For persistent or severe concerns, consult a qualified dermatologist. "
                     "Live AI responses can be enabled by configuring OPENAI_API_KEY in the app secrets.")
        db.add_chat_message(user_id, "assistant", reply)
        st.rerun()
    if not get_secret("OPENAI_API_KEY"):
        st.caption("Demo mode: configure OPENAI_API_KEY in Streamlit secrets to enable live AI.")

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
