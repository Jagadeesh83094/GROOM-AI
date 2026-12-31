import os
import streamlit as st

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

st.set_page_config(
    page_title="GROOM AI | Your personal grooming companion",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Brand styling ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@600;700&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #f7f7f2; }
.block-container { padding-top: 2rem; max-width: 1180px; }
.hero {
  background: linear-gradient(120deg,#102d25 0%,#245b47 58%,#7c9a7d 100%);
  padding: 2.2rem; border-radius: 24px; color: white; margin-bottom: 1.2rem;
}
.hero h1 { font-family: 'Playfair Display',serif; font-size: 2.7rem; margin: 0; color: white; }
.hero p { color: #e6eee7; font-size: 1.05rem; margin-bottom: 0; }
.eyebrow { text-transform: uppercase; letter-spacing: .16em; font-size: .72rem; color: #d7e8d9; font-weight: 700; }
.panel { background: white; padding: 1.25rem; border: 1px solid #e6e8df; border-radius: 18px; }
.small-muted { color: #65736a; font-size: .88rem; }
div[data-testid="stMetric"] { background: white; border: 1px solid #e6e8df; padding: 14px; border-radius: 14px; }
.stButton button { border-radius: 12px; }
h1,h2,h3 { color: #17392c; }
</style>
""", unsafe_allow_html=True)

# ---------- Session state ----------
defaults = {
    "name": "",
    "audience": "Woman",
    "skin_type": "Combination",
    "skin_concerns": ["Dullness"],
    "hair_type": "Wavy",
    "hair_concern": "Dryness",
    "budget": "Under ₹500",
    "routine_done": [],
    "saved_items": [],
    "chat": [],
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

def get_secret(name, default=""):
    """Read a Streamlit secret safely; local demo mode works without secrets.toml."""
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default

def get_ai_reply(messages, profile):
    """Use OpenAI only when an API key is configured; otherwise provide honest demo guidance."""
    api_key = os.getenv("OPENAI_API_KEY") or get_secret("OPENAI_API_KEY", "")
    if api_key and OpenAI:
        client = OpenAI(api_key=api_key)
        system = (
            "You are GROOM AI, a careful general personal-grooming assistant for adults. "
            "Give practical, non-diagnostic skincare, haircare and styling guidance. "
            "Do not diagnose diseases, prescribe medicines, promise hair regrowth, or claim certainty from photos. "
            "For severe, persistent, painful, bleeding or sudden symptoms, recommend a qualified clinician or dermatologist. "
            "Be budget-conscious for India, explain uncertainty, and ask a clarifying question when needed. "
            f"User profile: {profile}"
        )
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[{"role": "system", "content": system}] + messages,
            temperature=0.6,
        )
        return response.choices[0].message.content
    return (
        "Thanks for sharing. I’m currently in **demo mode**, so this reply is a general starter tip, "
        "not a personalised AI assessment. Keep your routine simple: use a gentle cleanser, a moisturiser "
        "that feels comfortable for your skin, and broad-spectrum SPF 30+ in the daytime. Introduce one "
        "new product at a time and stop if it causes irritation. For persistent or severe skin/scalp "
        "concerns, speak with a qualified dermatologist. Add an OpenAI API key in Streamlit secrets "
        "when you’re ready to enable live AI responses."
    )

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## ✨ GROOM AI")
    st.caption("YOUR PERSONAL GROOMING COMPANION")
    page = st.radio(
        "Navigate",
        ["Home", "My Profile", "Skincare Studio", "Hair & Style Studio", "AI Assistant", "My Routine", "Product Finder"],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption("Version 0.1 · Starter MVP")
    st.caption("Your data in this demo is stored in the current session only.")

profile = {
    "name": st.session_state.name or "Guest",
    "audience": st.session_state.audience,
    "skin_type": st.session_state.skin_type,
    "skin_concerns": st.session_state.skin_concerns,
    "hair_type": st.session_state.hair_type,
    "hair_concern": st.session_state.hair_concern,
    "budget": st.session_state.budget,
}

# ---------- Home ----------
if page == "Home":
    st.markdown("""
    <div class="hero">
      <div class="eyebrow">YOUR STYLE. YOUR BEAUTY. YOUR AI.</div>
      <h1>Feel good in your own skin.</h1>
      <p>A simpler way to build your skincare, haircare and everyday grooming routine.</p>
    </div>
    """, unsafe_allow_html=True)
    st.subheader(f"Welcome{', ' + st.session_state.name if st.session_state.name else ''} 👋")
    st.write("Explore your personal grooming studio. Start with a profile, then build a routine that fits your needs and budget.")
    cols = st.columns(3)
    with cols[0]:
        st.markdown("### 🫧 Skincare")
        st.write("Understand your skin type and create a simple daily routine.")
        if st.button("Open skincare", use_container_width=True):
            st.session_state["_nav"] = "Skincare Studio"
            st.rerun()
    with cols[1]:
        st.markdown("### 💇 Hair & style")
        st.write("Explore haircare habits and hairstyle inspiration.")
        if st.button("Open hair studio", use_container_width=True):
            st.session_state["_nav"] = "Hair & Style Studio"
            st.rerun()
    with cols[2]:
        st.markdown("### ✨ AI assistant")
        st.write("Ask general grooming questions and get practical guidance.")
        if st.button("Ask GROOM AI", use_container_width=True):
            st.session_state["_nav"] = "AI Assistant"
            st.rerun()
    st.info("Tip: Open **My Profile** first so the app can use your preferences when suggesting routines.")
    st.markdown("### A good routine starts with the basics")
    a, b, c = st.columns(3)
    a.metric("AM essentials", "Cleanse · Moisturise · SPF")
    b.metric("PM essentials", "Cleanse · Moisturise")
    c.metric("Best approach", "Simple & consistent")

# Support button navigation from Home
if st.session_state.get("_nav"):
    # Streamlit radio state is not reliably changed after instantiation; show a direct link-like notice.
    st.info(f"Use the sidebar to open **{st.session_state['_nav']}**.")
    st.session_state["_nav"] = ""

# ---------- Profile ----------
elif page == "My Profile":
    st.title("Your grooming profile")
    st.write("Set your preferences. This starter version keeps profile data in your current browser session.")
    with st.form("profile_form"):
        name = st.text_input("What should we call you?", value=st.session_state.name, max_chars=60)
        audience = st.selectbox("Profile", ["Woman", "Man", "Non-binary", "Prefer not to say"], index=["Woman","Man","Non-binary","Prefer not to say"].index(st.session_state.audience))
        st.markdown("#### Skin")
        skin_type = st.selectbox("Skin type", ["Not sure", "Normal", "Dry", "Oily", "Combination", "Sensitive"], index=["Not sure","Normal","Dry","Oily","Combination","Sensitive"].index(st.session_state.skin_type) if st.session_state.skin_type in ["Not sure","Normal","Dry","Oily","Combination","Sensitive"] else 0)
        skin_concerns = st.multiselect("Main skin concerns", ["Dryness", "Oiliness", "Dullness", "Uneven tone", "Occasional breakouts", "Sensitivity"], default=st.session_state.skin_concerns)
        st.markdown("#### Hair")
        hair_type = st.selectbox("Hair type", ["Straight", "Wavy", "Curly", "Coily", "Not sure"], index=["Straight","Wavy","Curly","Coily","Not sure"].index(st.session_state.hair_type))
        hair_concern = st.selectbox("Main hair concern", ["No specific concern", "Dryness", "Frizz", "Dandruff", "Hair fall", "Styling"], index=["No specific concern","Dryness","Frizz","Dandruff","Hair fall","Styling"].index(st.session_state.hair_concern))
        budget = st.selectbox("Typical product budget", ["Under ₹500", "₹500–₹1,500", "Above ₹1,500"], index=["Under ₹500","₹500–₹1,500","Above ₹1,500"].index(st.session_state.budget))
        saved = st.form_submit_button("Save profile", type="primary", use_container_width=True)
    if saved:
        st.session_state.name = name.strip()
        st.session_state.audience = audience
        st.session_state.skin_type = skin_type
        st.session_state.skin_concerns = skin_concerns
        st.session_state.hair_type = hair_type
        st.session_state.hair_concern = hair_concern
        st.session_state.budget = budget
        st.success("Profile saved for this session.")

# ---------- Skincare ----------
elif page == "Skincare Studio":
    st.title("🫧 Skincare Studio")
    st.write("A gentle, general-purpose starting point based on your selected skin preferences.")
    st.markdown(f"**Your current profile:** {profile['skin_type']} skin · {', '.join(profile['skin_concerns']) or 'No concerns selected'}")
    left, right = st.columns(2)
    with left:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.subheader("☀️ Morning")
        st.markdown("1. Gentle cleanser (or rinse if cleansing dries your skin).  \n2. Comfortable, non-irritating moisturiser.  \n3. Broad-spectrum SPF 30+ sunscreen; reapply as directed.")
        st.markdown('</div>', unsafe_allow_html=True)
    with right:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.subheader("🌙 Evening")
        st.markdown("1. Gently remove sunscreen and makeup.  \n2. Use a gentle cleanser.  \n3. Apply moisturiser.")
        st.markdown('</div>', unsafe_allow_html=True)
    st.warning("This is general cosmetic guidance, not a skin diagnosis. Patch-test new products and seek professional advice for persistent or severe symptoms.")

# ---------- Hair ----------
elif page == "Hair & Style Studio":
    st.title("💇 Hair & Style Studio")
    st.write(f"Your profile: **{profile['hair_type']} hair** · Main concern: **{profile['hair_concern']}**")
    st.subheader("Simple haircare habits")
    st.markdown("""
    - Choose shampoo based on your scalp needs and wash frequency.
    - Apply conditioner mainly to the lengths and ends if they feel dry.
    - Avoid excessive heat and tight hairstyles that pull on the hair.
    - Detangle gently, especially when hair is wet.
    - If hair loss is sudden, patchy or persistent, consult a dermatologist.
    """)
    st.subheader("Style inspiration")
    st.write("Try collecting reference photos of cuts and styles you like, then discuss hair texture, maintenance and suitability with a stylist.")
    st.caption("Virtual try-on is not included in this first version.")

# ---------- AI Assistant ----------
elif page == "AI Assistant":
    st.title("✨ GROOM AI Assistant")
    st.write("Ask about everyday skincare, haircare and grooming. Live AI is optional; demo guidance is available without an API key.")
    for item in st.session_state.chat:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])
    prompt = st.chat_input("Ask a grooming question…")
    if prompt:
        st.session_state.chat.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Preparing guidance..."):
                try:
                    reply = get_ai_reply(st.session_state.chat, profile)
                except Exception as exc:
                    reply = f"I couldn't reach the AI service. Please check the API configuration. Details: `{type(exc).__name__}`."
                st.markdown(reply)
        st.session_state.chat.append({"role": "assistant", "content": reply})
    if not (os.getenv("OPENAI_API_KEY") or get_secret("OPENAI_API_KEY", "")):
        st.caption("Demo mode: add OPENAI_API_KEY to Streamlit secrets to enable live AI. Never paste secret keys into public code.")

# ---------- Routine ----------
elif page == "My Routine":
    st.title("📅 My Routine")
    st.write("Tick off the habits you complete. This is a simple session-based tracker.")
    tasks = [
        "Morning: cleanse or rinse gently",
        "Morning: moisturise",
        "Morning: apply broad-spectrum sunscreen",
        "Evening: cleanse",
        "Evening: moisturise",
        "Hair: follow my chosen wash / care routine",
    ]
    for task in tasks:
        checked = task in st.session_state.routine_done
        new_value = st.checkbox(task, value=checked, key=f"routine_{task}")
        if new_value and task not in st.session_state.routine_done:
            st.session_state.routine_done.append(task)
        elif not new_value and task in st.session_state.routine_done:
            st.session_state.routine_done.remove(task)
    st.progress(len(st.session_state.routine_done) / len(tasks))
    st.caption(f"{len(st.session_state.routine_done)} of {len(tasks)} habits completed in this session.")

# ---------- Product Finder ----------
elif page == "Product Finder":
    st.title("🛍️ Product Finder")
    st.write("Starter examples to demonstrate the product discovery layout. These are not live listings or endorsements.")
    category = st.selectbox("Choose a category", ["Skincare", "Haircare", "Grooming essentials"])
    examples = {
        "Skincare": [
            ("Gentle cleanser", "Look for a mild, fragrance-free cleanser if your skin is sensitive.", "₹"),
            ("Basic moisturiser", "Choose a texture that feels comfortable and does not irritate.", "₹"),
            ("Broad-spectrum sunscreen", "Look for SPF 30 or higher and suitable UVA protection.", "₹₹"),
        ],
        "Haircare": [
            ("Gentle shampoo", "Choose according to scalp condition and wash frequency.", "₹"),
            ("Conditioner", "Consider a conditioner for dry lengths and ends.", "₹"),
            ("Heat protectant", "Useful if you regularly use heat styling tools.", "₹₹"),
        ],
        "Grooming essentials": [
            ("Comb or brush", "Choose a tool appropriate for your hair texture.", "₹"),
            ("Body moisturiser", "A simple moisturiser can help with dry skin.", "₹"),
            ("Lip balm", "Choose a comfortable balm; SPF can be useful for daytime.", "₹"),
        ],
    }
    for name, description, price in examples[category]:
        with st.container(border=True):
            col1, col2 = st.columns([4,1])
            with col1:
                st.subheader(name)
                st.write(description)
                st.caption("Example category · Check ingredients, suitability and current pricing before buying.")
            with col2:
                st.markdown(f"**Budget {price}**")
                if st.button("Save", key=f"save_{category}_{name}"):
                    if name not in st.session_state.saved_items:
                        st.session_state.saved_items.append(name)
                    st.success("Saved")
    if st.session_state.saved_items:
        st.markdown("### Saved ideas")
        st.write(", ".join(st.session_state.saved_items))

st.divider()
st.caption("GROOM AI is an early MVP. It provides general grooming information, not medical advice. Product examples are illustrative and are not verified listings.")
