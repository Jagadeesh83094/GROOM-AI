# GROOM AI — Streamlit MVP

A starter grooming companion for men and women, built with Streamlit.

## Run locally

1. Install Python 3.10 or newer.
2. Open this folder in VS Code.
3. Open the VS Code terminal in this folder.
4. Create and activate a virtual environment:

### Windows PowerShell
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks activation, use:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The app opens at http://localhost:8501.

## Optional live AI

The app works in demo mode without an API key. To enable live AI, create `.streamlit/secrets.toml` locally:

```toml
OPENAI_API_KEY = "your-secret-api-key"
OPENAI_MODEL = "gpt-4o-mini"
```

Never commit `secrets.toml` or expose your API key in frontend code. API usage may incur charges.

## Deploy on Streamlit Community Cloud

1. Create a GitHub account and a new public or private repository.
2. Upload `app.py`, `requirements.txt`, `.gitignore`, `.streamlit/config.toml`, and `README.md`.
3. Sign in at https://share.streamlit.io/ using GitHub.
4. Choose **Create app**, select the repository, branch and `app.py`.
5. Deploy.
6. For live AI, open the app's Settings → Secrets and add `OPENAI_API_KEY` and `OPENAI_MODEL`. Keep the key out of GitHub.

## MVP limitations

- Profile and routine data are stored in Streamlit session state, not a persistent database.
- No real user authentication is implemented.
- Product examples are illustrative, not live listings.
- AI is in demo mode until a valid API key is configured.
- No photo analysis or virtual try-on is included yet.

Before a public commercial launch, add persistent storage, authentication, privacy controls, abuse protection, monitoring and verified product data.
