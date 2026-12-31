# GROOM AI

A multi-user grooming companion built with Streamlit. It includes account registration and login, individual grooming profiles, persistent daily routine tracking, saved products, persistent AI chat history, and an integration for live Indian marketplace product listings.

## Run locally (Windows PowerShell)

    py -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    streamlit run app.py

If PowerShell blocks activation:

    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -m streamlit run app.py

The local app creates a SQLite database named groom_ai.db automatically. This file is ignored by Git.

## Optional live AI (Gemini Free Tier)

1. Open [Google AI Studio API keys](https://aistudio.google.com/apikey) and create a key in a project that is explicitly eligible for the Gemini API **Free Tier**.
2. Confirm the project has no Cloud Billing account linked and do not click Set up billing or upgrade.
3. Add the key to your local .streamlit/secrets.toml file:

       GEMINI_API_KEY = "your-secret-key"
       GEMINI_MODEL = "gemini-3.8-flash"

The app calls the Gemini Developer API directly. It does not configure billing, buy credits, or fall back to a paid model/provider. Free-tier quotas and eligibility are controlled by Google and can change; a key alone does not guarantee free-tier access. If Google returns a quota or eligibility error, the app displays a safe message and does not attempt a paid fallback. Never commit the key or paste it into chat. Check usage and limits in Google AI Studio.

## Live product search

Product Finder integrates with QuickCommerceAPI's documented multi-marketplace search endpoint. Supported marketplace selections currently include Nykaa, Amazon, Myntra, Tira and Purplle.

1. Review https://quickcommerceapi.com/docs and https://www.quickcommerceapi.com/pricing.
2. Create an account with the provider and obtain an API key.
3. Add the following to .streamlit/secrets.toml:

    QUICKCOMMERCE_API_KEY = "your-provider-key"
    PRODUCT_LAT = "17.3850"
    PRODUCT_LON = "78.4867"

The default coordinates are a Hyderabad city-centre reference point, not the user's precise location. Users can optionally save a six-digit Indian PIN code in My Profile; the app resolves it to an approximate area using OpenStreetMap Nominatim and sends the resulting coordinates and PIN code to the product provider. This is an area-level estimate, not exact-address geolocation. Marketplace catalog prices may be national; location-specific stock and delivery are not guaranteed. Product searches are cached for five minutes to limit unnecessary API calls. The app checks the provider's free-trial wallet before searching and only proceeds when the available balance is entirely free trial credits and is sufficient for the selected marketplaces. If any paid credits are present, the app disables product search because the provider API does not let the app select a specific wallet pack. Each successful marketplace search costs one credit; the balance-check endpoint is free. The app never buys credits or upgrades a plan. Do not commit secrets or paste keys into chat.

## Deployment and persistent storage

For deployment, configure a PostgreSQL database and set DATABASE_URL in the hosting provider's secrets. The app supports PostgreSQL through psycopg. SQLite is suitable for local development but should not be used as the persistent database on an ephemeral hosting filesystem.

Example secret name (use the connection string supplied by your database provider):

    DATABASE_URL = "postgresql://USER:PASSWORD@HOST:5432/DATABASE?sslmode=require"

Also add GEMINI_API_KEY and QUICKCOMMERCE_API_KEY if you want those integrations enabled. Keep all credentials in the hosting provider's secret manager. For Gemini, use a Free Tier project with no linked Cloud Billing account.

## Current safeguards and limitations

- Passwords are stored as salted PBKDF2-SHA256 hashes, never as plain text.
- User-owned profiles, routine entries, saved products and chat history are scoped by user ID.
- Product results are third-party marketplace data; check final price, seller, ingredients and availability on the retailer's page.
- The initial product location uses Hyderabad city-centre coordinates. A user-specific pincode/geocoding flow is a follow-up improvement.
- Before a public commercial launch, add email verification, password reset, robust login rate limiting, security review, privacy/retention controls, monitoring and provider terms review.
- Grooming guidance is general information, not medical diagnosis or treatment.

## Tests

Run the automated unit tests locally with:

    python -m unittest discover -s tests -v

GitHub Actions also compiles the Python files and runs the unit tests on pushes to development and on pull requests.
