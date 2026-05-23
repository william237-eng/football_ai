# Football Prediction AI

This repository contains a Streamlit app `app.py` that fetches competition and team data from football-data.org and generates match predictions (Poisson model) with an export feature.

## Quick local run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# set your API key as environment variable
$env:FD_API_KEY = "your_api_key_here"
streamlit run app.py
```

> Note: For local testing the app currently reads the API key from the `API_KEY` constant. For deployment, set your API key as an environment variable or use Streamlit Secrets.

## Deploy to Streamlit Community Cloud (recommended)

1. Push this repo to GitHub.
2. Go to https://share.streamlit.io and "New app" → connect your GitHub repo and select `app.py`.
3. In the app settings add a secret `FD_API_KEY` with your football-data.org token.
4. Deploy — Streamlit will install `requirements.txt` and expose a public URL.

## Deploy to Render

1. Push to GitHub.
2. On https://render.com create a new Web Service connected to your repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `streamlit run app.py --server.port $PORT`
5. Add environment variable `FD_API_KEY` in the Render dashboard.

## Deploy with Docker → Google Cloud Run

Build and push image:

```bash
docker build -t gcr.io/<PROJECT_ID>/football-ai:latest .
docker push gcr.io/<PROJECT_ID>/football-ai:latest
```

Then deploy with `gcloud run deploy` (configure `FD_API_KEY` as a secret or env var in Cloud Run).

## Files added
- `requirements.txt` — Python deps
- `Dockerfile` — container image
- `.gitignore`

## SportMonks (nouvelle source principale)

Cette version ajoute le support de SportMonks comme source principale de données (si vous fournissez une clé).
Vous pouvez créer un fichier `config.py` à la racine avec les paramètres suivants (optionnel) :

```python
SPORTMONKS_API_KEY = "<VOTRE_CLE_SPORTMONKS>"
SPORTMONKS_BASE_URL = "https://api.sportmonks.com/v3/football"
HEADERS = {"Accept": "application/json"}
```

Le fichier `config.py` est facultatif : l'application lira aussi `st.secrets` et les variables d'environnement `SPORTMONKS_API_KEY` ou `FD_API_KEY`.


If you want, I can:
- Create the Git repo locally and show the exact `git` commands to push.
- Prepare a minimal `app.yaml` for specific hosts.
- Create a GitHub Actions workflow to auto-deploy to Render/Cloud Run on push.

Which of these would you like me to do next?