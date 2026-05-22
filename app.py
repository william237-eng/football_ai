import streamlit as st
import requests
try:
    import numpy as np
except Exception:
    np = None
import logging
import os
import socket
import json
from pathlib import Path
from urllib.parse import urlparse
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from scipy.stats import poisson
from datetime import datetime
import functools
from requests.exceptions import RequestException
import difflib
import unicodedata
import io
import math
from typing import Optional
import threading
import time

# PDF generation libs (optional)
PDF_LIB_AVAILABLE = True
try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib import colors
    from reportlab.lib.utils import ImageReader
except Exception:
    PDF_LIB_AVAILABLE = False

try:
    from PIL import Image, ImageDraw, ImageFont
except Exception:
    Image = None

# -----------------------------------
# CONFIG PAGE
# -----------------------------------

st.set_page_config(
    page_title="Football AI",
    layout="centered"
)

# Simple in-memory API log for debugging
if 'api_logs' not in st.session_state:
    st.session_state['api_logs'] = []

logger = logging.getLogger('football_ai')
logger.setLevel(logging.DEBUG)

def api_log(msg: str):
    try:
        st.session_state['api_logs'].append(f"{datetime.utcnow().isoformat()} - {msg}")
    except Exception:
        pass

def check_dns(hostname: str) -> bool:
    try:
        ip = socket.gethostbyname(hostname)
        api_log(f"DNS OK: {hostname} -> {ip}")
        return True
    except Exception as e:
        api_log(f"DNS FAIL: {hostname} -> {e}")
        return False


def cache_write(name: str, data: dict):
    try:
        p = CACHE_DIR / f"{name}.json"
        with p.open('w', encoding='utf8') as f:
            json.dump(data, f)
    except Exception:
        pass


def cache_read(name: str):
    try:
        p = CACHE_DIR / f"{name}.json"
        if not p.exists():
            return None
        with p.open('r', encoding='utf8') as f:
            return json.load(f)
    except Exception:
        return None


def api_get(url: str, params: dict = None, headers: dict = None, timeout: int = None, verify: bool = True):
    """Robust GET: DNS check, session with retries, timeout, verify, raise_for_status, JSON parse, cache fallback."""
    timeout = timeout or REQUEST_TIMEOUT
    # dynamic headers: allow session override for Football-Data API key
    hdrs = (headers.copy() if headers else HEADERS.copy())
    # use configured Football-Data key from code/env only (no UI override)
    fd_key = FD_API_KEY or os.getenv('FOOTBALL_DATA_API_KEY')
    if fd_key:
        hdrs['X-Auth-Token'] = fd_key

    # If this is a football-data.org call but we don't have a key, skip to avoid 403
    try:
        parsed_host = urlparse(url).hostname or ""
    except Exception:
        parsed_host = ""
    if parsed_host and 'football-data.org' in parsed_host.lower():
        fd_key_check = FD_API_KEY or os.getenv('FOOTBALL_DATA_API_KEY')
        if not fd_key_check:
            api_log('Football-Data API key missing; skipping football-data.org request to avoid 403')
            return None

    # DNS pre-check
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
    except Exception:
        hostname = None

    if hostname and not check_dns(hostname):
        api_log(f"DNS resolution failed for {hostname}. Using offline cache if available.")
        # try cache
        c = cache_read('competitions')
        if c:
            api_log("Loaded competitions from cache")
            return c
        # else raise a ConnectionError to be handled by caller
        raise requests.ConnectionError(f"DNS resolution failed for {hostname}")

    api_log(f"REQUEST -> {url} params={params} headers_keys={list(hdrs.keys())} timeout={timeout} verify={verify}")
    try:
        resp = SESSION.get(url, headers=hdrs, params=params, timeout=timeout, verify=verify)
        api_log(f"RESPONSE <- {url} status={resp.status_code}")
        resp.raise_for_status()
        try:
            data = resp.json()
            return data
        except ValueError:
            api_log(f"Invalid JSON from {url}")
            return None
    except requests.Timeout as te:
        api_log(f"Timeout when calling {url}: {te}")
        raise
    except requests.ConnectionError as ce:
        api_log(f"Connection error when calling {url}: {ce}")
        raise
    except requests.HTTPError as he:
        api_log(f"HTTP error when calling {url}: {he}")
        raise
    except Exception as e:
        api_log(f"Unexpected error when calling {url}: {e}")
        raise

# -----------------------------------
# 🔑 API CONFIG
# -----------------------------------

# Do NOT hardcode API keys. Prefer environment variables or Streamlit sidebar inputs.
API_KEY = os.getenv("FOOTBALL_DATA_API_KEY")

# default headers include User-Agent; auth header filled dynamically from session or env
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) FootballPredictionAI/1.0",
}

REQUEST_TIMEOUT = int(os.getenv("FOOTBALL_REQUEST_TIMEOUT", "20"))  # seconds for each HTTP call

# football-data.org config
FD_API_KEY = API_KEY
FD_HEADERS = {"X-Auth-Token": FD_API_KEY, "User-Agent": HEADERS.get("User-Agent")}
FD_BASE = os.getenv("FOOTBALL_DATA_BASE", "https://api.football-data.org/v4")
# Allow local keys file for deployment convenience (local_keys.py)
try:
    import local_keys
    if getattr(local_keys, 'SPORTMONKS_KEY', None):
        SPORTMONKS_KEY = local_keys.SPORTMONKS_KEY
    if getattr(local_keys, 'FOOTBALL_DATA_API_KEY', None):
        FD_API_KEY = local_keys.FOOTBALL_DATA_API_KEY
        FD_HEADERS['X-Auth-Token'] = FD_API_KEY
except Exception:
    pass

# API-FOOTBALL fallback config (optional)
API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY")
API_FOOTBALL_BASE = os.getenv("API_FOOTBALL_BASE", "https://api-football-v1.p.rapidapi.com/v3")

# cache directory for offline mode
CACHE_DIR = Path.cwd() / ".cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Create a requests Session with retries
SESSION = requests.Session()
retries = Retry(total=3, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504), allowed_methods=frozenset(['GET','POST','PUT']))
adapter = HTTPAdapter(max_retries=retries)
SESSION.mount('https://', adapter)
SESSION.mount('http://', adapter)

# --- SportMonks integration (primary data source) ---
if 'SPORTMONKS_KEY' not in globals():
    SPORTMONKS_KEY = None
# Prefer Streamlit secrets, then environment variable. Do NOT hardcode keys here.
try:
    # Streamlit secrets (if configured)
    if hasattr(st, 'secrets') and st.secrets.get('SPORTMONKS_API_KEY'):
        SPORTMONKS_KEY = st.secrets.get('SPORTMONKS_API_KEY')
except Exception:
    pass
if not SPORTMONKS_KEY:
    SPORTMONKS_KEY = os.getenv('SPORTMONKS_API_KEY')

if not SPORTMONKS_KEY:
    api_log('WARNING: SPORTMONKS_API_KEY not set. SportMonks disabled; football-data.org will be used as primary if available.')
# Default to SportMonks v3 football base; allow overrides via SPORTMONKS_BASE env var.
# Official new base format per v3: https://api.sportmonks.com/v3/football
SPORTMONKS_BASE = os.getenv('SPORTMONKS_BASE', 'https://api.sportmonks.com/v3/football')

# Optional: list of alternate bases to try if an endpoint is unavailable or returns deprecation/403.
alts_env = os.getenv('SPORTMONKS_ALTERNATE_BASES')
if alts_env:
    SPORTMONKS_ALTERNATES = [b.strip() for b in alts_env.split(',') if b.strip()]
else:
    SPORTMONKS_ALTERNATES = [
        'https://api.sportmonks.com/v3/football',
        'https://api.sportmonks.com/v3',
        'https://soccer.sportmonks.com/api/v3',
    ]

def sportmonks_get(path: str, params: dict = None, timeout: int = None):
    """Call SportMonks API (simple wrapper). Returns JSON or None on failure."""
    global SPORTMONKS_BASE
    timeout = timeout or REQUEST_TIMEOUT
    # use configured key from code/env only (no UI override)
    key = SPORTMONKS_KEY or os.getenv('SPORTMONKS_API_KEY')
    if not key:
        api_log('SportMonks key missing; skipping SportMonks request')
        return None
    params = params.copy() if params else {}
    # SportMonks expects api_token as query param
    params.setdefault('api_token', key)
    # build request URL from configured base
    url = f"{SPORTMONKS_BASE.rstrip('/')}/{path.lstrip('/')}"
    api_log(f"SportMonks REQUEST -> {url} params_keys={list(params.keys())}")
    # DNS check
    try:
        parsed = urlparse(url)
        if parsed.hostname and not check_dns(parsed.hostname):
            api_log(f"SportMonks DNS fail for {parsed.hostname}")
            return None
    except Exception:
        pass
    try:
        resp = SESSION.get(url, params=params, timeout=timeout, headers={'User-Agent': HEADERS.get('User-Agent')}, verify=True)
        api_log(f"SportMonks RESPONSE <- {url} status={getattr(resp,'status_code',None)}")
        if resp.status_code == 200:
            try:
                return resp.json()
            except Exception:
                return None

        # If we get a 403 or 404 that looks like an endpoint change, try alternate base URLs
        if resp.status_code in (403, 404):
            body_text = ''
            try:
                body_text = str(resp.json())
            except Exception:
                try:
                    body_text = resp.text or ''
                except Exception:
                    body_text = ''
            if 'deprecated' in body_text.lower() or 'api 2' in body_text.lower() or 'does not exists' in body_text.lower() or resp.status_code == 404:
                api_log('SportMonks endpoint issue detected; attempting alternate bases')
                tried = set()
                # ensure current base is first in candidates
                candidates = [SPORTMONKS_BASE] + [b for b in SPORTMONKS_ALTERNATES if b != SPORTMONKS_BASE]
                for b in candidates:
                    if not b:
                        continue
                    if b in tried:
                        continue
                    tried.add(b)
                    try:
                        new_url = f"{b.rstrip('/')}/{path.lstrip('/')}"
                        api_log(f"Retrying SportMonks with base {b}: {new_url}")
                        r2 = SESSION.get(new_url, params=params, timeout=timeout, headers={'User-Agent': HEADERS.get('User-Agent')}, verify=True)
                        api_log(f"Retry RESPONSE <- {new_url} status={getattr(r2,'status_code',None)}")
                        if r2.status_code == 200:
                            try:
                                SPORTMONKS_BASE = b
                            except Exception:
                                pass
                            try:
                                return r2.json()
                            except Exception:
                                return None
                    except Exception:
                        continue
        return None
    except requests.Timeout as te:
        api_log(f"SportMonks timeout when calling {url}: {te}")
        return None
    except requests.ConnectionError as ce:
        api_log(f"SportMonks connection error when calling {url}: {ce}")
        return None
    except Exception as e:
        api_log(f"SportMonks unexpected error when calling {url}: {e}")
        return None


def get_fixtures_sm(date_from: str = None, date_to: str = None, status: str = None, limit: int = 50):
    """Fetch fixtures from SportMonks with optional date range and status."""
    params = {}
    if date_from:
        params['from'] = date_from
    if date_to:
        params['to'] = date_to
    if status:
        params['status'] = status
    params['include'] = 'localTeam,visitorTeam,league,venue,statistics'
    data = sportmonks_get('/fixtures', params=params)
    if not data:
        return None
    return data.get('data', [])[:limit]


def get_live_fixtures_sm(limit: int = 50):
    """Return live fixtures (status live) from SportMonks."""
    # try recent live cache first
    cached = _read_live_cache()
    if cached:
        try:
            return cached[:limit]
        except Exception:
            return cached

    data = get_fixtures_sm(status='live', limit=limit)
    if data:
        return data
    # fallback to demo cache entries marked LIVE only if user allowed demo
    if _allow_demo:
        demo = cache_read('demo_matches')
        if not demo:
            try:
                p = CACHE_DIR / 'demo_matches.json'
                if p.exists():
                    with p.open('r', encoding='utf8') as f:
                        demo = json.load(f)
            except Exception:
                demo = None
        if demo:
            live_demo = [d for d in demo if str(d.get('status', '')).upper() == 'LIVE']
            return live_demo[:limit]
    return None


def get_fixture_stats_sm(fixture_id: int):
    """Return statistics for a fixture (possession, shots, corners, fouls, cards, xG if available)."""
    data = sportmonks_get(f"/fixtures/{fixture_id}", params={'include': 'statistics,events'})
    if not data:
        return None
    return data.get('data')


def get_standings_sm(league_id: int):
    """Return standings for a league/season (attempt common SportMonks endpoints)."""
    data = sportmonks_get(f"/standings/season/{league_id}")
    if not data:
        return None
    return data.get('data')


def get_team_form_sm(team_id: int, limit: int = 5):
    """Return recent results for a team using SportMonks fixtures endpoint."""
    params = {'team_id': team_id, 'limit': limit}
    data = sportmonks_get('/fixtures/team/' + str(team_id), params={'include': 'localTeam,visitorTeam', 'page': 1})
    if not data:
        return None
    return data.get('data')[:limit]


def get_h2h_sm(team_a: int, team_b: int, limit: int = 10):
    """Return H2H fixtures between two teams using SportMonks (if endpoint available)."""
    # SportMonks may not have a direct H2H endpoint; use fixtures with both teams filter
    params = {'teams': f"{team_a},{team_b}", 'limit': limit, 'include': 'localTeam,visitorTeam'}
    data = sportmonks_get('/fixtures', params=params)
    if not data:
        return None
    # filter matches where teams faced each other
    results = []
    for f in data.get('data', []):
        lt = f.get('localteam_id') or f.get('localTeam', {}).get('data', {}).get('id')
        vt = f.get('visitorteam_id') or f.get('visitorTeam', {}).get('data', {}).get('id')
        if lt and vt and ((lt == team_a and vt == team_b) or (lt == team_b and vt == team_a)):
            results.append(f)
    return results


# -----------------------------
# Provider adapters + normalization
# -----------------------------
class SportMonksProvider:
    def __init__(self, base: str = None, key: str = None):
        self.base = base or SPORTMONKS_BASE
        self.key = key or SPORTMONKS_KEY

    def _call(self, path: str, params: dict = None, timeout: int = None):
        params = params.copy() if params else {}
        if self.key:
            params.setdefault('api_token', self.key)
        return sportmonks_get(path, params=params, timeout=timeout)

    def leagues(self, params: dict = None):
        return self._call('/leagues', params=params)

    def fixtures(self, params: dict = None):
        return self._call('/fixtures', params=params)

    def fixtures_by_date(self, date: str):
        return self._call(f'/fixtures/date/{date}')

    def livescores(self, params: dict = None):
        return self._call('/livescores', params=params)

    def livescores_inplay(self, params: dict = None):
        return self._call('/livescores/inplay', params=params)

    def fixture(self, fixture_id: int, include: str = None):
        p = {}
        if include:
            p['include'] = include
        return self._call(f'/fixtures/{fixture_id}', params=p)

    def fixture_stats(self, fixture_id: int):
        return self.fixture(fixture_id, include='statistics,events')

    def head_to_head(self, team1: int, team2: int):
        return self._call(f'/fixtures/head-to-head/{team1}/{team2}')

    def teams(self, params: dict = None):
        return self._call('/teams', params=params)

    def team(self, team_id: int):
        return self._call(f'/teams/{team_id}')

    def standings(self, season_id: int):
        return self._call(f'/standings/seasons/{season_id}')

    def odds_pre_match(self, fixture_id: int):
        return self._call(f'/odds/pre-match/fixtures/{fixture_id}')


class FootballDataProvider:
    def __init__(self, base: str = None, key: str = None):
        self.base = base or FD_BASE
        self.key = key or FD_API_KEY

    def _call(self, path: str, params: dict = None, timeout: int = None):
        url = f"{self.base.rstrip('/')}/{path.lstrip('/')}"
        hdrs = {'User-Agent': HEADERS.get('User-Agent')}
        if self.key:
            hdrs['X-Auth-Token'] = self.key
        return api_get(url, params=params, headers=hdrs, timeout=timeout)

    def fixtures(self, params: dict = None):
        return self._call('/matches', params=params)

    def fixture(self, fixture_id: int):
        return self._call(f'/matches/{fixture_id}')

    def teams(self, params: dict = None):
        return self._call('/teams', params=params)

    def team(self, team_id: int):
        return self._call(f'/teams/{team_id}')


def _safe_get(d: dict, *keys, default=None):
    for k in keys:
        if not d:
            continue
        v = d.get(k)
        if v is not None:
            return v
    return default


def normalize_match_sm(raw: dict) -> dict:
    if not raw:
        return {}
    # Support different SportMonks shapes: nested objects under localTeam/visitorTeam or flat keys
    def team_info(side):
        # side: 'local' or 'visitor'
        if side == 'local':
            tid = raw.get('localteam_id') or _safe_get(raw, 'localTeam', 'data', default={}).get('id')
            tname = raw.get('localteam_name') or _safe_get(raw, 'localTeam', 'data', default={}).get('name')
        else:
            tid = raw.get('visitorteam_id') or _safe_get(raw, 'visitorTeam', 'data', default={}).get('id')
            tname = raw.get('visitorteam_name') or _safe_get(raw, 'visitorTeam', 'data', default={}).get('name')
        return tid, tname

    home_id, home_name = team_info('local')
    away_id, away_name = team_info('visitor')

    # scores may be in 'scores' or 'scores' nested or 'scores' keys
    home_score = _safe_get(raw, 'scores', default={}).get('localteam') or raw.get('localteam_score') or _safe_get(raw, 'scores', 'localteam')
    away_score = _safe_get(raw, 'scores', default={}).get('visitorteam') or raw.get('visitorteam_score') or _safe_get(raw, 'scores', 'visitorteam')

    return {
        'id': raw.get('id'),
        'provider': 'sportmonks',
        'datetime': raw.get('starting_at') or raw.get('time') or raw.get('date') or raw.get('starting_at_timestamp'),
        'status': raw.get('status') or raw.get('time_status') or raw.get('verdict'),
        'home_team_id': home_id,
        'away_team_id': away_id,
        'home_team_name': home_name,
        'away_team_name': away_name,
        'home_score': home_score,
        'away_score': away_score,
        'league_id': raw.get('league_id') or _safe_get(raw, 'league', 'data', default={}).get('id'),
        'venue_id': raw.get('venue_id') or _safe_get(raw, 'venue', 'data', default={}).get('id'),
        'raw': raw,
    }


def normalize_team_sm(raw: dict) -> dict:
    if not raw:
        return {}
    return {
        'id': raw.get('id') or raw.get('team_id'),
        'name': raw.get('name') or raw.get('common_name') or raw.get('short_code'),
        'country': raw.get('country'),
        'founded': raw.get('founded'),
        'raw': raw,
    }


# Provider selection: prefer SportMonks if key present
ACTIVE_PROVIDER = None
try:
    if SPORTMONKS_KEY:
        ACTIVE_PROVIDER = SportMonksProvider()
    else:
        ACTIVE_PROVIDER = FootballDataProvider()
except Exception:
    ACTIVE_PROVIDER = FootballDataProvider()


# Replace the earlier helpers to use provider and normalization
def get_fixtures_sm(date_from: str = None, date_to: str = None, status: str = None, limit: int = 50):
    params = {}
    if date_from:
        params['from'] = date_from
    if date_to:
        params['to'] = date_to
    if status:
        params['status'] = status
    params.setdefault('include', 'participants,statistics,league,venue,events,lineups,odds')
    try:
        raw = ACTIVE_PROVIDER.fixtures(params=params)
    except Exception:
        raw = None
    if not raw:
        return None
    items = raw.get('data', []) if isinstance(raw, dict) and 'data' in raw else raw
    normalized = [normalize_match_sm(r) for r in items]
    return normalized[:limit]


def get_live_fixtures_sm(limit: int = 50):
    cached = _read_live_cache()
    if cached:
        try:
            return cached[:limit]
        except Exception:
            return cached
    try:
        raw = ACTIVE_PROVIDER.livescores()
    except Exception:
        raw = None
    if not raw:
        if _allow_demo:
            demo = cache_read('demo_matches')
            if demo:
                live_demo = [d for d in demo if str(d.get('status', '')).upper() == 'LIVE']
                return live_demo[:limit]
        return None
    items = raw.get('data', []) if isinstance(raw, dict) and 'data' in raw else raw
    return [normalize_match_sm(r) for r in items][:limit]


def get_fixture_stats_sm(fixture_id: int):
    try:
        raw = ACTIVE_PROVIDER.fixture_stats(fixture_id)
    except Exception:
        raw = None
    if not raw:
        return None
    # return normalized container
    return normalize_match_sm(raw.get('data') if isinstance(raw, dict) and 'data' in raw else raw)


def get_standings_sm(league_id: int):
    try:
        raw = ACTIVE_PROVIDER.standings(league_id)
    except Exception:
        raw = None
    if not raw:
        return None
    return raw.get('data', []) if isinstance(raw, dict) and 'data' in raw else raw


def get_team_form_sm(team_id: int, limit: int = 5):
    try:
        raw = ACTIVE_PROVIDER.fixtures(params={'team_id': team_id, 'include': 'participants,statistics', 'limit': limit})
    except Exception:
        raw = None
    if not raw:
        return None
    items = raw.get('data', []) if isinstance(raw, dict) and 'data' in raw else raw
    return [normalize_match_sm(r) for r in items][:limit]


def get_h2h_sm(team_a: int, team_b: int, limit: int = 10):
    try:
        raw = ACTIVE_PROVIDER.head_to_head(team_a, team_b)
    except Exception:
        raw = None
    if not raw:
        return None
    items = raw.get('data', []) if isinstance(raw, dict) and 'data' in raw else raw
    return [normalize_match_sm(r) for r in items][:limit]

# -----------------------------------
# TITLE
# -----------------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;800&display=swap');
:root{--bg:#e6f7ff;--card:#ffffff;--muted:#64748b;--accent:#0ea5a4;--accent-2:#2563eb}
/* Global layout */
html, body, .stApp, .reportview-container, .main, .block-container {
    background: var(--bg) !important;
    font-family: 'Inter', system-ui, Arial !important;
}
.app-container{max-width:1100px;width:100%;margin:16px auto;padding:12px 16px;box-sizing:border-box}
.app-header{display:flex;align-items:center;gap:14px;margin-bottom:12px}
.logo{width:72px;height:72px;border-radius:14px;background:linear-gradient(135deg,var(--accent),var(--accent-2));display:flex;align-items:center;justify-content:center;color:white;font-size:34px;box-shadow:0 6px 18px rgba(2,6,23,0.08)}
.title{font-size:28px;font-weight:800;color:#0f172a;margin:0}
.subtitle{color:var(--muted);margin-top:4px;font-size:13px}
.card{background:rgba(255,255,255,0.98);padding:16px;border-radius:12px;box-shadow:0 6px 24px rgba(2,6,23,0.04);width:100%;box-sizing:border-box}

/* Inputs layout */
.inputs-row{display:flex;gap:12px;flex-wrap:wrap;align-items:flex-start}
.input-col{flex:1;min-width:150px;box-sizing:border-box}
.muted{color:var(--muted)}

/* Make images responsive */
.stImage img, img{max-width:100%;height:auto;display:block;border-radius:8px}

/* Streamlit form elements styling */
.stSelectbox div[data-baseweb="select"]{border-radius:14px;transition:all .22s ease}
.stTextInput>div>div>input{border-radius:14px !important;transition:all .22s ease}
.stButton>button{background:linear-gradient(90deg,var(--accent),var(--accent-2));border:none;color:white;padding:12px 16px;border-radius:14px;box-shadow:0 12px 24px rgba(37,99,235,0.18);transition:transform .2s ease,box-shadow .2s ease}
.stButton>button:hover{transform:translateY(-1px)}
.stButton>button:focus-visible{outline:2px solid rgba(14,165,233,0.5);outline-offset:3px}

/* Modern glassmorphism + cards */
.glass-card{background:rgba(255,255,255,0.78);backdrop-filter:blur(16px);border:1px solid rgba(255,255,255,0.65);box-shadow:0 18px 42px rgba(15,23,42,0.10);border-radius:28px;padding:24px;transition:transform .25s ease,box-shadow .25s ease}
.team-card{background:linear-gradient(180deg, rgba(255,255,255,0.96), rgba(236,246,255,0.94));border:1px solid rgba(37,99,235,0.16);border-radius:24px;box-shadow:0 16px 34px rgba(37,99,235,0.12);padding:20px;transition:transform .25s ease,box-shadow .25s ease}
.team-card:hover{transform:translateY(-4px);box-shadow:0 22px 48px rgba(37,99,235,0.16)}
.team-header{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:18px}
.team-title{font-size:18px;font-weight:700;color:#0f172a;margin:0;letter-spacing:.02em}
.team-subtitle{font-size:12px;color:#475569}
.badge-pill{display:inline-flex;align-items:center;gap:6px;padding:7px 14px;background:rgba(37,99,235,0.12);color:#1d4ed8;border-radius:999px;font-size:12px;font-weight:700}
.team-logo{border-radius:18px;border:1px solid rgba(37,99,235,0.14);box-shadow:0 10px 24px rgba(15,23,42,0.08)}
.vs-badge{display:flex;align-items:center;justify-content:center;width:88px;height:88px;border-radius:999px;background:linear-gradient(135deg,rgba(59,130,246,0.18),rgba(14,165,233,0.24));border:1px solid rgba(37,99,235,0.24);font-size:22px;font-weight:800;color:#1d4ed8;position:relative;z-index:1;box-shadow:0 18px 36px rgba(37,99,235,0.14)}
.vs-badge::before{content:'';position:absolute;inset:0;border-radius:999px;box-shadow:0 0 0 1px rgba(59,130,246,0.12),0 0 32px rgba(56,189,248,0.12)}
.split-row{display:flex;gap:18px;flex-wrap:wrap;align-items:flex-start}
.side-column{flex:1;min-width:280px}
.field-note{font-size:13px;color:#475569;margin-top:6px}
.match-card, .prediction-card, .analysis-card{background:rgba(255,255,255,0.86);border-radius:24px;border:1px solid rgba(37,99,235,0.16);box-shadow:0 18px 40px rgba(15,23,42,0.08);padding:18px;transition:transform .25s ease,box-shadow .25s ease;margin-bottom:18px}
.match-card:hover, .prediction-card:hover, .analysis-card:hover{transform:translateY(-4px);box-shadow:0 26px 52px rgba(37,99,235,0.14)}
.card-badge{display:inline-flex;align-items:center;gap:8px;padding:8px 12px;border-radius:999px;font-size:12px;font-weight:700;background:rgba(14,165,233,0.12);color:#0f172a;margin-bottom:12px}
.pill-green{background:rgba(22,163,74,0.14);color:#15803d}
.pill-orange{background:rgba(251,146,60,0.14);color:#c2410c}
.pill-red{background:rgba(239,68,68,0.14);color:#b91c1c}
.confidence-pill{display:inline-flex;align-items:center;gap:10px;padding:10px 16px;border-radius:999px;font-size:14px;font-weight:700;background:rgba(59,130,246,0.12);color:#1d4ed8;margin-bottom:18px;box-shadow:0 10px 22px rgba(15,23,42,0.08)}
.stat-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:14px;margin-top:18px}
.stat-item{background:rgba(255,255,255,0.96);border:1px solid rgba(15,23,42,0.06);border-radius:18px;padding:14px;min-height:100px;display:flex;flex-direction:column;justify-content:space-between}
.stat-label{font-size:12px;color:#64748b;text-transform:uppercase;letter-spacing:.08em;margin-bottom:6px}
.stat-value{font-size:20px;font-weight:700;color:#0f172a}
.prob-bar{height:12px;background:rgba(15,23,42,0.08);border-radius:999px;overflow:hidden;margin-top:10px}
.prob-bar-inner{height:100%;border-radius:999px;background:linear-gradient(135deg,#0ea5a4,#2563eb)}
.heat-bar{height:10px;background:rgba(248,113,113,0.13);border-radius:999px;overflow:hidden;margin-top:8px}
.heat-bar-inner{height:100%;border-radius:999px;background:linear-gradient(90deg,#fb7185,#f97316)}
.analysis-header{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
.analysis-tag{font-size:13px;color:#475569}
.confidence-tag{font-size:12px;color:#475569}

/* Responsive rules for small screens */
@media (max-width:920px){
  .split-row{flex-direction:column}
  .vs-badge{margin:0 auto}
}
@media (max-width:720px){
  .team-card{padding:18px}
  .app-container{margin:8px;padding:10px}
  .stButton>button{width:100%}
}

/* Tweak very small screens */
@media (max-width:380px){
  .title{font-size:18px}
  .subtitle{font-size:12px}
}

/* Footer styling */
.app-footer{margin:24px auto 40px;padding:14px;border-radius:12px;max-width:1100px;background:linear-gradient(90deg,var(--accent),var(--accent-2));color:white;text-align:center;font-weight:700;box-shadow:0 12px 30px rgba(37,99,235,0.12)}
.app-footer p{margin:0;font-size:13px}

</style>
<div class="app-container">
    <div class="app-header">
        <div class="logo">⚽</div>
        <div>
            <div class="title">Football Prediction AI</div>
            <div class="subtitle">Prédiction de score avec API Football + Poisson</div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# Premium header CSS tweak
st.markdown("""
<style>
.premium-header{background:linear-gradient(90deg,#0ea5a4,#2563eb);padding:18px;border-radius:18px;color:white;margin-bottom:18px;text-align:center;box-shadow:0 16px 40px rgba(37,99,235,0.14);}
.premium-title{font-size:22px;font-weight:800;letter-spacing:.02em}
.premium-sub{font-size:13px;opacity:.95}
@media (max-width:720px){.premium-title{font-size:18px}}
</style>
""", unsafe_allow_html=True)

# Runtime settings: demo disabled (strict live-only mode)
_allow_demo = False
_auto_refresh = False
try:
    _refresh_interval = int(os.getenv('REFRESH_INTERVAL', '30'))
except Exception:
    _refresh_interval = 30

# Decide whether remote APIs are enabled (at least one key from code/env/local_keys)
_HAS_SM = bool(SPORTMONKS_KEY or os.getenv('SPORTMONKS_API_KEY'))
_HAS_FD = bool(FD_API_KEY or os.getenv('FOOTBALL_DATA_API_KEY') or FD_API_KEY)

# Ensure local_keys override (idempotent) so local file keys are always respected
try:
    import local_keys as _lk
    SPORTMONKS_KEY = getattr(_lk, 'SPORTMONKS_KEY', SPORTMONKS_KEY)
    FD_API_KEY = getattr(_lk, 'FOOTBALL_DATA_API_KEY', FD_API_KEY)
    if FD_API_KEY:
        FD_HEADERS['X-Auth-Token'] = FD_API_KEY
except Exception:
    pass


# -----------------------------------
# GET TEAM STATS
# -----------------------------------

@st.cache_data(ttl=3600, show_spinner=False)
def get_competitions_fd():
    """Return a list of competitions (dicts) filtered for leagues/cups."""
    # Try SportMonks first (primary)
    try:
        sm = get_competitions_sm()
        if sm:
            api_log("Using SportMonks competitions as primary source")
            return sm
    except Exception:
        api_log("SportMonks competitions fetch failed; falling back to football-data.org")

    data = None
    try:
        data = api_get(f"{FD_BASE}/competitions", timeout=REQUEST_TIMEOUT, verify=True)
    except requests.HTTPError as he:
        code = he.response.status_code if getattr(he, 'response', None) is not None else 'N/A'
        msg = he.response.text[:500] if getattr(he, 'response', None) is not None else str(he)
        api_log(f"HTTPError {code} when fetching competitions: {msg}")
        st.error(f"Erreur API football-data.org ({code}): {msg}")
        # continue to fallback
    except requests.Timeout:
        api_log("Timeout when fetching competitions")
        st.error("Timeout lors de la récupération des compétitions depuis football-data.org")
    except requests.ConnectionError as ce:
        api_log(f"Connection error when fetching competitions: {ce}")
        msg = str(ce)
        if 'Failed to resolve' in msg or 'getaddrinfo failed' in msg:
            st.error("Erreur réseau: impossible de résoudre le nom de domaine api.football-data.org (vérifiez DNS/proxy).")
        else:
            st.error("Connexion refusée pour football-data.org")
    except Exception as e:
        api_log(f"Failed to load competitions from football-data.org: {e}")
        st.error("Erreur inattendue lors de l'appel API football-data.org")

    # if we couldn't load via API, fallback to curated list
    if not isinstance(data, dict) or not data.get('competitions'):
        api_log("Using fallback competitions list")
        comps = [
            {"id": "PL", "name": "Premier League", "area": "England", "area_code": "GB"},
            {"id": "PD", "name": "LaLiga", "area": "Spain", "area_code": "ES"},
            {"id": "BL1", "name": "Bundesliga", "area": "Germany", "area_code": "DE"},
            {"id": "SA", "name": "Serie A", "area": "Italy", "area_code": "IT"},
            {"id": "FL1", "name": "Ligue 1", "area": "France", "area_code": "FR"},
            {"id": "CL", "name": "Champions League", "area": "Europe", "area_code": "EU"},
        ]
        return comps

    comps = data.get("competitions") if isinstance(data, dict) else []
    result = []
    keywords = ["league", "cup", "division", "championship", "liga", "serie", "premier", "coupe"]
    for c in comps:
        name = c.get("name", "")
        area = c.get("area", {})
        area_name = area.get("name") or ""
        # try common area code fields
        area_code = area.get("code") or area.get("id") or None
        # try to find a flag image for the area
        area_flag = area.get("ensignUrl") or area.get("flag") or area.get("icon") or None
        ctype = c.get("type") or c.get("plan") or ""
        keep = False
        if isinstance(ctype, str) and ctype.upper() in ("LEAGUE", "CUP"):
            keep = True
        else:
            lower = name.lower()
            if any(k in lower for k in keywords):
                keep = True
        if keep:
            cid = c.get("id") or c.get("code")
            result.append({
                "id": cid,
                "name": name,
                "area": area_name,
                "area_code": area_code,
                "area_flag": area_flag,
                "code": c.get("code")
            })

    # sort by area then name
    result = sorted(result, key=lambda x: (x.get("area") or "", x.get("name") or ""))
    try:
        cache_write('competitions', result)
    except Exception:
        pass
    return result


@st.cache_data(ttl=1200, show_spinner=False)
def get_teams_for_competition(comp_id):
    # Try SportMonks first
    try:
        # SportMonks teams endpoint (attempt common pattern)
        sm_resp = sportmonks_get(f"/teams/league/{comp_id}")
        if sm_resp and isinstance(sm_resp, dict) and sm_resp.get('data'):
            teams_list = sm_resp.get('data')
            result = []
            for t in teams_list:
                crest = t.get('logo') or t.get('image_path') or None
                if isinstance(crest, str) and crest.startswith('http:'):
                    crest = crest.replace('http:', 'https:')
                result.append({'id': t.get('id'), 'name': t.get('name'), 'crestUrl': crest})
            result = sorted(result, key=lambda x: (x.get('name') or ""))
            return result
    except Exception:
        api_log(f"SportMonks teams fetch failed for comp {comp_id}")

    try:
        data = api_get(f"{FD_BASE}/competitions/{comp_id}/teams", timeout=REQUEST_TIMEOUT, verify=True)
    except requests.HTTPError as he:
        code = he.response.status_code if getattr(he, 'response', None) is not None else 'N/A'
        msg = he.response.text[:500] if getattr(he, 'response', None) is not None else str(he)
        api_log(f"HTTPError {code} when fetching teams for {comp_id}: {msg}")
        st.error(f"Erreur API football-data.org ({code}) lors du chargement des équipes")
        return []
    except requests.Timeout:
        api_log(f"Timeout when fetching teams for {comp_id}")
        st.error("Timeout lors du chargement des équipes")
        return []
    except requests.ConnectionError as ce:
        api_log(f"Connection error when fetching teams for {comp_id}: {ce}")
        msg = str(ce)
        if 'Failed to resolve' in msg or 'getaddrinfo failed' in msg:
            st.error("Erreur réseau: impossible de résoudre le nom de domaine api.football-data.org (vérifiez DNS/proxy).")
        else:
            st.error("Connexion refusée lors du chargement des équipes")
        return []
    except Exception as e:
        api_log(f"Failed to load teams for competition {comp_id}: {e}")
        return []

    teams = data.get("teams", []) if isinstance(data, dict) else []
    # return list of dicts with name, id and crest
    result = []
    for t in teams:
        # try common crest/logo fields
        crest = t.get("crestUrl") or t.get("crest") or t.get("logo") or t.get("crestUrlLarge") or None
        # normalize http -> https when possible
        if isinstance(crest, str) and crest.startswith("http:"):
            crest = crest.replace("http:", "https:")
        result.append({"id": t.get("id"), "name": t.get("name"), "crestUrl": crest})
    result = sorted(result, key=lambda x: (x.get("name") or ""))
    try:
        cache_write(f"teams_{comp_id}", result)
    except Exception:
        pass
    return result


def get_team_stats_by_id(team_id: int, comp_id: int):
    """Compute attack/defense averages from finished matches for the given competition."""
    try:
        hdrs = HEADERS.copy()
        # use configured Football-Data key from code/env only
        fd_key = FD_API_KEY or os.getenv('FOOTBALL_DATA_API_KEY')
        if fd_key:
            hdrs['X-Auth-Token'] = fd_key
        obj = SESSION.get(f"{FD_BASE}/teams/{team_id}/matches?competitions={comp_id}&status=FINISHED", headers=hdrs, timeout=REQUEST_TIMEOUT)
        data = obj.json()
    except RequestException:
        return None

    matches = data.get("matches", []) if isinstance(data, dict) else []
    if not matches:
        return None

    goals_for = 0
    goals_against = 0
    matches_played = 0
    btts = 0
    team_name = None

    for m in matches:
        try:
            home = m.get("homeTeam", {})
            away = m.get("awayTeam", {})
            home_id = home.get("id")
            away_id = away.get("id")
            if team_name is None and (home_id == team_id or away_id == team_id):
                team_name = home.get("name") if home_id == team_id else away.get("name")
            score = m.get("score", {}).get("fullTime", {})
            home_goals = score.get("home") if score.get("home") is not None else 0
            away_goals = score.get("away") if score.get("away") is not None else 0
        except Exception:
            continue

        # count match
        if home_goals is None or away_goals is None:
            continue
        matches_played += 1
        if int(team_id) == int(home_id):
            goals_for += home_goals
            goals_against += away_goals
        else:
            goals_for += away_goals
            goals_against += home_goals

        if home_goals > 0 and away_goals > 0:
            btts += 1

    if matches_played == 0:
        return None

    attack = goals_for / matches_played
    defense = goals_against / matches_played
    btts_rate = btts / matches_played * 100

    return {
        "attack": attack,
        "defense": defense,
        "matches": matches_played,
        "goals_for": goals_for,
        "goals_against": goals_against,
        "btts_rate": btts_rate,
        "name": team_name,
    }

# -----------------------------------
# POISSON MODEL
# -----------------------------------

def calculate_probabilities(home_attack, away_attack):
    max_goals = 5
    probabilities = {}

    for h in range(max_goals + 1):
        for a in range(max_goals + 1):
            prob = (
                poisson.pmf(h, home_attack) *
                poisson.pmf(a, away_attack)
            ) * 100
            probabilities[f"{h}-{a}"] = prob

    sorted_results = sorted(
        probabilities.items(),
        key=lambda x: x[1],
        reverse=True
    )

    return sorted_results[:3]


def top_exact_scores_from_models(home_attack, away_attack, sim_results: dict = None, probs: dict = None, n: int = 5):
    """Return top n exact scores combining Poisson probabilities and simulation results.

    - `probs` expected as dict {(h,a): probability (0-1)} like from full_score_distribution
    - `sim_results` expected as dict {(h,a): percent}
    """
    combined = {}
    # use full distribution if provided
    if probs:
        for (h, a), p in probs.items():
            combined[(h, a)] = combined.get((h, a), 0) + p * 100
    # merge simulation results (already percent)
    if sim_results:
        for k, v in sim_results.items():
            # sim_results keys may be tuples
            if isinstance(k, tuple):
                combined[k] = combined.get(k, 0) + v
            else:
                # fallback: key like '1-0'
                parts = str(k).split('-')
                if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                    kk = (int(parts[0]), int(parts[1]))
                    combined[kk] = combined.get(kk, 0) + v

    # normalize and sort
    items = sorted(combined.items(), key=lambda x: x[1], reverse=True)
    top = items[:n]
    return [(f"{h}-{a}", score) for (h, a), score in top]


def full_score_distribution(home_attack, away_attack, max_goals=6):
    """Return full score matrix and marginals as probabilities (not percent)."""
    probs = {}
    for h in range(max_goals + 1):
        for a in range(max_goals + 1):
            probs[(h, a)] = poisson.pmf(h, home_attack) * poisson.pmf(a, away_attack)

    # marginals
    home_dist = {h: sum(p for (x, y), p in probs.items() if x == h) for h in range(max_goals + 1)}
    away_dist = {a: sum(p for (x, y), p in probs.items() if y == a) for a in range(max_goals + 1)}
    return probs, home_dist, away_dist


def compute_1x2(probs):
    home_win = sum(p for (h, a), p in probs.items() if h > a)
    draw = sum(p for (h, a), p in probs.items() if h == a)
    away_win = sum(p for (h, a), p in probs.items() if h < a)
    return {"home": home_win * 100, "draw": draw * 100, "away": away_win * 100}


def compute_over_under(probs, threshold=2.5):
    over = sum(p for (h, a), p in probs.items() if (h + a) > threshold)
    under = sum(p for (h, a), p in probs.items() if (h + a) <= threshold)
    return {"over": over * 100, "under": under * 100}


def compute_btts(probs):
    btts = sum(p for (h, a), p in probs.items() if h > 0 and a > 0)
    return btts * 100


def simulate_match(home_attack, away_attack, sims=5000, deterministic: bool = True, seed_str: str = None):
    """Monte-Carlo simulate matches using Poisson sampling; returns empirical distributions.

    If `deterministic` is True and numpy is available, use a seeded RNG to make results stable
    for the same inputs (useful for UI consistency). `seed_str` can provide a custom seed.
    """
    results = {}
    home_goals = []
    away_goals = []

    # Deterministic path using numpy Generator if available
    if deterministic and np is not None:
        try:
            base = seed_str or f"{home_attack}-{away_attack}"
            seed_val = abs(hash(base)) % (2 ** 32)
            rng = np.random.default_rng(seed_val)
            home_samples = rng.poisson(lam=home_attack, size=sims)
            away_samples = rng.poisson(lam=away_attack, size=sims)
            for h, a in zip(home_samples, away_samples):
                key = (int(h), int(a))
                results[key] = results.get(key, 0) + 1
                home_goals.append(h)
                away_goals.append(a)
        except Exception:
            # fallback to non-deterministic path below
            pass

    if not results:
        for _ in range(sims):
            h = poisson.rvs(home_attack)
            a = poisson.rvs(away_attack)
            key = (int(h), int(a))
            results[key] = results.get(key, 0) + 1
            home_goals.append(h)
            away_goals.append(a)

    # convert counts to percentages
    for k in list(results.keys()):
        results[k] = results[k] / sims * 100

    import statistics
    avg_home = statistics.mean(home_goals) if home_goals else 0
    avg_away = statistics.mean(away_goals) if away_goals else 0

    return results, avg_home, avg_away


def estimate_xg_proxy(attack, defense):
    """Estimate xG as proxy from attack and opposition defense (simple average)."""
    return attack


def get_team_form(team_id, comp_id=None, last_n=5):
    """Return last_n results for a team as list of 'W','D','L' and form summary."""
    params = {}
    if comp_id:
        params['competitions'] = comp_id
    params['status'] = 'FINISHED'
    try:
        hdrs = HEADERS.copy()
        # use configured Football-Data key from code/env only
        fd_key = FD_API_KEY or os.getenv('FOOTBALL_DATA_API_KEY')
        if fd_key:
            hdrs['X-Auth-Token'] = fd_key
        obj = SESSION.get(f"{FD_BASE}/teams/{team_id}/matches", headers=hdrs, params=params, timeout=REQUEST_TIMEOUT)
        data = obj.json()
    except RequestException:
        return None

    matches = data.get('matches', []) if isinstance(data, dict) else []
    # sort by utcDate desc
    matches = sorted(matches, key=lambda m: m.get('utcDate') or '', reverse=True)
    results = []
    for m in matches[:last_n]:
        score = m.get('score', {}).get('fullTime', {})
        hg = score.get('home') if score.get('home') is not None else 0
        ag = score.get('away') if score.get('away') is not None else 0
        home = m.get('homeTeam', {}).get('id')
        if home == team_id:
            if hg > ag:
                results.append('W')
            elif hg == ag:
                results.append('D')
            else:
                results.append('L')
        else:
            if ag > hg:
                results.append('W')
            elif ag == hg:
                results.append('D')
            else:
                results.append('L')

    return results


def get_team_stats_fd(team_name: str, competition_code: str):
    """Find team in a competition via football-data.org and compute home attack/defense averages."""
    def normalize(s: str) -> str:
        s = s.lower().strip()
        s = unicodedata.normalize("NFD", s)
        s = "".join(c for c in s if not unicodedata.combining(c))
        return "".join(ch for ch in s if ch.isalnum() or ch.isspace())

    norm_query = normalize(team_name)

    # get teams in competition
    try:
        hdrs = HEADERS.copy()
        # use configured Football-Data key from code/env only
        fd_key = FD_API_KEY or os.getenv('FOOTBALL_DATA_API_KEY')
        if fd_key:
            hdrs['X-Auth-Token'] = fd_key
        teams_obj = SESSION.get(f"{FD_BASE}/competitions/{competition_code}/teams", headers=hdrs, timeout=REQUEST_TIMEOUT)
        teams_resp = teams_obj.json()
    except RequestException:
        return None

    teams = teams_resp.get("teams", []) if isinstance(teams_resp, dict) else []
    if not teams:
        return None

    names = []
    id_map = {}
    name_map = {}
    for t in teams:
        name = t.get("name", "")
        tid = t.get("id")
        nn = normalize(name)
        names.append(nn)
        id_map[nn] = tid
        name_map[nn] = name

    team_id = None
    matched_name = None
    if norm_query in id_map:
        team_id = id_map[norm_query]
        matched_name = name_map[norm_query]
    else:
        matches = difflib.get_close_matches(norm_query, names, n=1, cutoff=0.6)
        if matches:
            matched = matches[0]
            team_id = id_map.get(matched)
            matched_name = name_map.get(matched)

    if not team_id:
        return None

    # fetch finished matches for team in competition
    try:
        hdrs = HEADERS.copy()
        # use configured Football-Data key from code/env only
        fd_key = FD_API_KEY or os.getenv('FOOTBALL_DATA_API_KEY')
        if fd_key:
            hdrs['X-Auth-Token'] = fd_key
        matches_obj = SESSION.get(f"{FD_BASE}/teams/{team_id}/matches?competitions={competition_code}&status=FINISHED", headers=hdrs, timeout=REQUEST_TIMEOUT)
        matches_resp = matches_obj.json()
    except RequestException:
        return None

    matches = matches_resp.get("matches", []) if isinstance(matches_resp, dict) else []

    goals_for_home = 0
    goals_against_home = 0
    matches_home = 0

    for m in matches:
        try:
            home = m.get("homeTeam", {}).get("id")
            away = m.get("awayTeam", {}).get("id")
            score = m.get("score", {}).get("fullTime", {})
            home_goals = score.get("home") if score.get("home") is not None else 0
            away_goals = score.get("away") if score.get("away") is not None else 0
        except Exception:
            continue

        if home == team_id:
            goals_for_home += home_goals
            goals_against_home += away_goals
            matches_home += 1

    if matches_home == 0:
        # fallback to overall averages
        goals_for_all = 0
        goals_against_all = 0
        matches_all = 0
        for m in matches:
            try:
                home = m.get("homeTeam", {}).get("id")
                away = m.get("awayTeam", {}).get("id")
                score = m.get("score", {}).get("fullTime", {})
                home_goals = score.get("home") if score.get("home") is not None else 0
                away_goals = score.get("away") if score.get("away") is not None else 0
            except Exception:
                continue

            if home == team_id:
                goals_for_all += home_goals
                goals_against_all += away_goals
                matches_all += 1
            elif away == team_id:
                goals_for_all += away_goals
                goals_against_all += home_goals
                matches_all += 1

        if matches_all == 0:
            return None
        attack = goals_for_all / matches_all
        defense = goals_against_all / matches_all
    else:
        attack = goals_for_home / matches_home
        defense = goals_against_home / matches_home

    # compute overall stats similar to get_team_stats_by_id
    goals_for = 0
    goals_against = 0
    matches_played = 0
    btts = 0
    for m in matches:
        try:
            home = m.get("homeTeam", {}).get("id")
            away = m.get("awayTeam", {}).get("id")
            score = m.get("score", {}).get("fullTime", {})
            home_goals = score.get("home") if score.get("home") is not None else 0
            away_goals = score.get("away") if score.get("away") is not None else 0
        except Exception:
            continue
        matches_played += 1
        if home == team_id:
            goals_for += home_goals
            goals_against += away_goals
        else:
            goals_for += away_goals
            goals_against += home_goals
        if home_goals > 0 and away_goals > 0:
            btts += 1

    if matches_played == 0:
        return None

    attack_overall = goals_for / matches_played
    defense_overall = goals_against / matches_played
    btts_rate = btts / matches_played * 100

    return {
        "attack": attack_overall,
        "defense": defense_overall,
        "matches": matches_played,
        "goals_for": goals_for,
        "goals_against": goals_against,
        "btts_rate": btts_rate,
        "name": matched_name,
    }


def get_head_to_head(comp_id, home_id, away_id):
    """Return head-to-head stats for two teams within a competition."""
    try:
        hdrs = HEADERS.copy()
        # use configured Football-Data key from code/env only
        fd_key = FD_API_KEY or os.getenv('FOOTBALL_DATA_API_KEY')
        if fd_key:
            hdrs['X-Auth-Token'] = fd_key
        obj = SESSION.get(f"{FD_BASE}/competitions/{comp_id}/matches?status=FINISHED", headers=hdrs, timeout=REQUEST_TIMEOUT)
        data = obj.json()
    except RequestException:
        return None

    matches = data.get("matches", []) if isinstance(data, dict) else []
    h2h_matches = []
    for m in matches:
        home = m.get("homeTeam", {}).get("id")
        away = m.get("awayTeam", {}).get("id")
        if (home == home_id and away == away_id) or (home == away_id and away == home_id):
            h2h_matches.append(m)

    if not h2h_matches:
        return {"count": 0}

    count = len(h2h_matches)
    home_goals = 0
    away_goals = 0
    btts = 0
    home_wins = 0
    away_wins = 0
    draws = 0
    for m in h2h_matches:
        score = m.get("score", {}).get("fullTime", {})
        hg = score.get("home") if score.get("home") is not None else 0
        ag = score.get("away") if score.get("away") is not None else 0
        h = m.get("homeTeam", {}).get("id")
        a = m.get("awayTeam", {}).get("id")
        if h == home_id and a == away_id:
            home_goals += hg
            away_goals += ag
            if hg > ag:
                home_wins += 1
            elif ag > hg:
                away_wins += 1
            else:
                draws += 1
        else:
            # reversed
            home_goals += ag
            away_goals += hg
            if ag > hg:
                home_wins += 1
            elif hg > ag:
                away_wins += 1
            else:
                draws += 1
        if hg > 0 and ag > 0:
            btts += 1

    return {
        "count": count,
        "home_goals": home_goals,
        "away_goals": away_goals,
        "btts": btts,
        "home_wins": home_wins,
        "away_wins": away_wins,
        "draws": draws,
    }


def safe_get_json(url: str, params: dict = None):
    try:
        return api_get(url, params=params, timeout=REQUEST_TIMEOUT, verify=True)
    except requests.HTTPError as he:
        api_log(f"HTTP error in safe_get_json for {url}: {he}")
        return None
    except requests.Timeout:
        api_log(f"Timeout in safe_get_json for {url}")
        return None
    except requests.ConnectionError:
        api_log(f"Connection error in safe_get_json for {url}")
        return None
    except Exception as e:
        api_log(f"Unknown error in safe_get_json for {url}: {e}")
        return None


def parse_match_datetime(dt_str: str):
    if not dt_str:
        return ""
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M UTC")
    except Exception:
        return dt_str


@st.cache_data(ttl=900, show_spinner=False)
def get_matches_today(limit: int = 8):
    today = datetime.utcnow().date().isoformat()
    data = None
    # Try SportMonks fixtures first
    try:
        sm = sportmonks_get('/fixtures', params={'from': today, 'to': today})
        if sm and isinstance(sm, dict) and sm.get('data'):
            raw_matches = sm.get('data')[:limit]
        else:
            raw_matches = []
    except Exception:
        raw_matches = []
    if not raw_matches:
        try:
            data = safe_get_json(f"{FD_BASE}/matches", {"dateFrom": today, "dateTo": today})
            raw_matches = data.get('matches', []) if isinstance(data, dict) else []
        except Exception:
            raw_matches = []
    if not data or not raw_matches:
        # try cached demo fallback only if user allowed
        if _allow_demo:
            demo = cache_read('demo_matches')
            if not demo:
                # attempt to read demo file directly
                try:
                    p = CACHE_DIR / 'demo_matches.json'
                    if p.exists():
                        with p.open('r', encoding='utf8') as f:
                            demo = json.load(f)
                except Exception:
                    demo = None
            if demo:
                # normalize demo entries into same shape
                demo_list = demo[:limit]
                results = []
                for match in demo_list:
                    results.append({
                        "home_id": match.get('home_id'),
                        "away_id": match.get('away_id'),
                        "home_name": match.get('home_name'),
                        "away_name": match.get('away_name'),
                        "home_logo": match.get('home_logo'),
                        "away_logo": match.get('away_logo'),
                        "competition_label": match.get('competition_label'),
                        "competition_id": match.get('competition_id'),
                        "competition_name": match.get('competition_name'),
                        "competition_area": match.get('competition_area'),
                        "competition_flag": match.get('competition_flag'),
                        "status": match.get('status') or 'N/A',
                        "utc_datetime": match.get('utc_datetime') or '',
                        "venue": match.get('venue') or 'N/A',
                    })
                return results
        return []

    raw_matches = data.get("matches", []) if isinstance(data, dict) else []
    results = []
    for match in raw_matches[:limit]:
        comp = match.get("competition", {})
        comp_area = comp.get("area", {})
        comp_obj = {
            "id": comp.get("id"),
            "name": comp.get("name"),
            "area": comp_area.get("name") if isinstance(comp_area, dict) else "",
            "area_code": comp_area.get("code") if isinstance(comp_area, dict) else "",
            "code": comp.get("code"),
        }
        comp_label = format_competition_label(comp_obj)
        comp_id = comp_obj.get("id") or comp_obj.get("code")
        home = match.get("homeTeam", {})
        away = match.get("awayTeam", {})
        home_name = home.get("name") or "Domicile"
        away_name = away.get("name") or "Extérieur"

        team_logos = {}
        if comp_id:
            try:
                comp_teams = get_teams_for_competition(comp_id)
                team_logos = {t.get("name"): t.get("crestUrl") for t in comp_teams}
            except Exception:
                team_logos = {}

        results.append({
            "home_id": home.get("id"),
            "away_id": away.get("id"),
            "home_name": home_name,
            "away_name": away_name,
            "home_logo": team_logos.get(home_name),
            "away_logo": team_logos.get(away_name),
            "competition_label": comp_label,
            "competition_id": comp_id,
            "competition_name": comp_obj.get("name"),
            "competition_area": comp_obj.get("area"),
            "competition_flag": country_code_to_emoji(comp_obj.get("area_code") or ""),
            "status": match.get("status") or "N/A",
            "utc_datetime": parse_match_datetime(match.get("utcDate") or ""),
            "venue": match.get("venue") or match.get("stadium") or "N/A",
        })
    return results


def compute_threshold_probabilities(home_attack, away_attack):
    probs, home_dist, away_dist = full_score_distribution(home_attack, away_attack, max_goals=6)
    thresholds = {}
    thresholds[0.5] = sum(p for (h, a), p in probs.items() if h + a > 0) * 100
    thresholds[1.5] = sum(p for (h, a), p in probs.items() if h + a > 1) * 100
    thresholds[2.5] = sum(p for (h, a), p in probs.items() if h + a > 2) * 100
    thresholds[3.5] = sum(p for (h, a), p in probs.items() if h + a > 3) * 100
    thresholds[4.5] = sum(p for (h, a), p in probs.items() if h + a > 4) * 100
    return thresholds, probs, home_dist, away_dist


def score_confidence(home_stats, away_stats, home_form, away_form, oneXtwo, btts_prob):
    score = 50.0
    if home_form:
        score += sum(3 if x == 'W' else 1 if x == 'D' else -2 for x in home_form)
    if away_form:
        score += sum(3 if x == 'W' else 1 if x == 'D' else -2 for x in away_form)
    if oneXtwo.get('home') > 55 or oneXtwo.get('away') > 55:
        score += 8
    if btts_prob > 65:
        score += 5
    if abs(oneXtwo.get('home') - oneXtwo.get('away')) < 12:
        score -= 4
    if home_stats and away_stats:
        score += (home_stats.get('attack', 0) + away_stats.get('attack', 0)) * 4
        score -= (home_stats.get('defense', 0) + away_stats.get('defense', 0)) * 2
    return max(10, min(98, round(score)))


def confidence_class(score: float):
    if score >= 75:
        return 'pill-green'
    if score >= 55:
        return 'pill-orange'
    return 'pill-red'


def format_probability_bar(value: float, label: str):
    width = max(2, min(100, int(value)))
    return f"<div><div style='font-size:12px;color:#475569;margin-bottom:6px'>{label} {value:.1f}%</div><div class='prob-bar'><div class='prob-bar-inner' style='width:{width}%;'></div></div></div>"


def analyze_match_advanced(home_attack, away_attack, home_form, away_form, h2h, home_stats=None, away_stats=None):
    thresholds, probs, home_dist, away_dist = compute_threshold_probabilities(home_attack, away_attack)
    home_win = sum(p for (h, a), p in probs.items() if h > a) * 100
    draw = sum(p for (h, a), p in probs.items() if h == a) * 100
    away_win = sum(p for (h, a), p in probs.items() if h < a) * 100
    btts = compute_btts(probs)
    clean_sheet_home = sum(p for (h, a), p in probs.items() if a == 0) * 100
    clean_sheet_away = sum(p for (h, a), p in probs.items() if h == 0) * 100
    total_goals_expected = home_attack + away_attack
    first_goal_bias = max(0, min(100, 50 + (home_attack - away_attack) * 12))
    home_to_score_first = first_goal_bias
    away_to_score_first = 100 - first_goal_bias
    match_flow = 'Ouvert' if thresholds[2.5] >= 58 else 'Fermé'
    offense_intensity = min(100, max(20, int((home_attack + away_attack) * 22)))
    upset_risk = min(100, max(10, int(abs(home_win - away_win) < 18 and btts > 55 and thresholds[2.5] > 60 and 70 or 35)))
    confidence = score_confidence(home_stats, away_stats, home_form, away_form, {'home': home_win, 'draw': draw, 'away': away_win}, btts)
    recommendation = 'SAFE' if confidence >= 72 else 'MEDIUM' if confidence >= 55 else 'RISKY'
    odds_type = 'Favori solide' if max(home_win, away_win) >= 60 else 'Match équilibré' if abs(home_win - away_win) < 12 else 'Danger potentiel'
    best_over = 'Over 2.5' if thresholds[2.5] >= 62 else 'Over 1.5' if thresholds[1.5] >= 70 else 'Over 0.5'
    best_btts = 'BTTS Oui' if btts >= 64 else 'BTTS Non'
    score_exact = max(sorted(probs.items(), key=lambda x: x[1], reverse=True), key=lambda x: x[1])[0]
    return {
        'home_win': home_win,
        'draw': draw,
        'away_win': away_win,
        'btts_prob': btts,
        'thresholds': thresholds,
        'clean_sheet_home': clean_sheet_home,
        'clean_sheet_away': clean_sheet_away,
        'total_goals_expected': total_goals_expected,
        'first_goal_home': home_to_score_first,
        'first_goal_away': away_to_score_first,
        'match_flow': match_flow,
        'offense_intensity': offense_intensity,
        'upset_risk': upset_risk,
        'confidence': confidence,
        'recommendation': recommendation,
        'recommendation_label': odds_type,
        'best_over': best_over,
        'best_btts': best_btts,
        'score_exact': score_exact,
        'confidence_class': confidence_class(confidence),
        'home_dist': home_dist,
        'away_dist': away_dist,
        'probs': probs,
    }


@st.cache_data(ttl=3600, show_spinner=False)
def geomancy_prediction_engine(match_datetime: str, home_name: str, away_name: str):
    """A playful deterministic 'geomancy' engine using letter numerology and date/time.

    Returns a dict with mystic score, spiritually favored team, dominant energy and risk.
    This is intentionally non-statistical and kept as a separate, premium feature.
    """
    import random

    # normalize and simple letter->number mapping A=1..Z=26
    def name_value(name: str):
        s = ''.join(ch for ch in name.upper() if 'A' <= ch <= 'Z')
        total = sum((ord(ch) - 64) for ch in s)
        return total

    hv = name_value(home_name)
    av = name_value(away_name)

    # date vibrations
    try:
        # match_datetime is like 'YYYY-MM-DD HH:MM UTC' or ISO
        digits = [int(ch) for ch in match_datetime if ch.isdigit()]
        date_seed = sum(digits)
    except Exception:
        date_seed = 7

    seed = (hv + av + date_seed) % 997
    rnd = random.Random(seed)

    # figure index (1..16) like geomantic figures
    figure = (hv * 3 + av * 2 + date_seed) % 16 + 1
    energy_score = (hv % 9) * 11 + (av % 7) * 7 + (date_seed % 5) * 13
    energy_norm = max(1, min(100, energy_score % 101))

    # favored spiritually (lower numerical vibration may indicate calm favor)
    favored = home_name if hv % 2 == 0 else away_name

    # mystic score derived from simple modular math
    mystic_home = (hv % 4) + (date_seed % 3) + rnd.randint(0, 2)
    mystic_away = (av % 4) + (date_seed % 3) + rnd.randint(0, 2)

    mystic_score = f"{mystic_home}-{mystic_away}"

    # risk level (lower energy_norm -> calmer -> lower risk)
    if energy_norm >= 75:
        risk = 'High'
    elif energy_norm >= 45:
        risk = 'Medium'
    else:
        risk = 'Low'

    # confidence is intentionally lower than stats
    confidence = max(5, min(85, int(50 + (hv - av) % 11 - (energy_norm // 20))))

    return {
        'mystic_score': mystic_score,
        'favored': favored,
        'energy': energy_norm,
        'figure': figure,
        'risk': risk,
        'confidence': confidence,
    }


@st.cache_data(ttl=900, show_spinner=False)
def fuse_predictions(stat_analysis: dict, geomancy: dict, weight_geomancy: float = 0.15):
    """Fuse statistical and geomantic predictions into a final decision.

    weight_geomancy is a small weight by default; stat_analysis dominates.
    """
    # stat_analysis contains 'confidence', 'home_win','away_win','draw','btts_prob','score_exact'
    stat_conf = stat_analysis.get('confidence', 50)
    geom_conf = geomancy.get('confidence', 30)

    # normalize confidences
    s_w = (100 - weight_geomancy * 100) * (stat_conf / 100.0)
    g_w = weight_geomancy * 100 * (geom_conf / 100.0)
    total = s_w + g_w if (s_w + g_w) > 0 else 1

    # choose final 1X2 by weighted probabilities
    home = stat_analysis.get('home_win', 0)
    draw = stat_analysis.get('draw', 0)
    away = stat_analysis.get('away_win', 0)

    # apply small geom influence to nudge outcome
    # if geomancy favors one team, nudge that side
    favored = geomancy.get('favored')
    nudge = 3 if favored and (favored == stat_analysis.get('home_name')) else -3

    home_adj = home + (g_w / total) * (5 if favored == stat_analysis.get('home_name') else 0)
    away_adj = away + (g_w / total) * (5 if favored == stat_analysis.get('away_name') else 0)

    # final outcome
    final_probs = {'home': home_adj, 'draw': draw, 'away': away_adj}
    final_outcome = max(final_probs, key=final_probs.get)

    # final score: prefer statistical exact but blend mystic digits
    stat_score = stat_analysis.get('score_exact', (1, 1))
    try:
        sh, sa = stat_score
    except Exception:
        # if it's string like '1-0'
        try:
            parts = str(stat_score).split('-')
            sh, sa = int(parts[0]), int(parts[1])
        except Exception:
            sh, sa = 1, 1

    mparts = geomancy.get('mystic_score', '1-1').split('-')
    gh, ga = int(mparts[0]) if mparts and mparts[0].isdigit() else 1, int(mparts[1]) if len(mparts) > 1 and mparts[1].isdigit() else 1

    # blend scores with small influence
    final_h = max(0, round((sh * (1 - weight_geomancy)) + (gh * weight_geomancy)))
    final_a = max(0, round((sa * (1 - weight_geomancy)) + (ga * weight_geomancy)))

    global_conf = min(99, max(10, int((s_w + g_w) / 2)))

    # scenario text
    scenario = f"{final_h}-{final_a} ({final_outcome.upper()})"

    # risk of bet: hinge on stat_analysis recommendation and geomancy risk
    stat_risk = 100 - stat_conf
    geom_risk = 100 if geomancy.get('risk') == 'High' else 50 if geomancy.get('risk') == 'Medium' else 20
    bet_risk = int((stat_risk * 0.8 + geom_risk * 0.2) * (1 - (global_conf / 200)))

    recommendation = 'STAKE' if global_conf >= 75 else 'CONSIDER' if global_conf >= 55 else 'AVOID'

    return {
        'final_score': f"{final_h}-{final_a}",
        'final_outcome': final_outcome,
        'global_confidence': global_conf,
        'scenario': scenario,
        'bet_risk': bet_risk,
        'recommendation': recommendation,
    }


def build_top_predictions(matches):
    cards = []
    for match in matches:
        if not match.get('competition_id') or not match.get('home_id') or not match.get('away_id'):
            continue
        try:
            home_stats = get_team_stats_by_id(match['home_id'], match['competition_id'])
            away_stats = get_team_stats_by_id(match['away_id'], match['competition_id'])
            if not home_stats or not away_stats:
                continue
            home_attack = home_stats.get('attack', 0)
            away_attack = away_stats.get('attack', 0)
            analysis = analyze_match_advanced(home_attack, away_attack, get_team_form(match['home_id'], match['competition_id']), get_team_form(match['away_id'], match['competition_id']), None, home_stats, away_stats)
            cards.append({
                'match': match,
                'analysis': analysis,
                'score_value': max(analysis['home_win'], analysis['draw'], analysis['away_win']),
            })
        except Exception:
            continue
    cards = sorted(cards, key=lambda x: x['score_value'], reverse=True)
    return cards[:5]


def check_api_connectivity():
    """Return a dict with connectivity status for football-data and optional API-Football."""
    res = {"dns_ok": False, "fd_ok": False, "fd_status": None, "fallback_available": False}
    try:
        parsed = urlparse(FD_BASE)
        host = parsed.hostname
        res['dns_ok'] = check_dns(host) if host else False
        if res['dns_ok']:
            try:
                hdrs = HEADERS.copy()
                # use configured Football-Data key from code/env only
                fd_key = FD_API_KEY or os.getenv('FOOTBALL_DATA_API_KEY')
                if fd_key:
                    hdrs['X-Auth-Token'] = fd_key
                r = SESSION.get(f"{FD_BASE}/competitions", headers=hdrs, timeout=REQUEST_TIMEOUT, verify=True)
                res['fd_status'] = r.status_code
                res['fd_ok'] = r.status_code == 200
            except Exception as e:
                api_log(f"Connectivity check call failed: {e}")
    except Exception:
        pass
    res['fallback_available'] = bool(API_FOOTBALL_KEY)
    return res


def build_recommendation_badge(reco):
    if reco == 'SAFE':
        return '🟢 SAFE'
    if reco == 'MEDIUM':
        return '🟡 MEDIUM'
    return '🔴 RISKY'


def build_risk_label(score):
    if score >= 75:
        return 'Low Risk'
    if score >= 55:
        return 'Medium Risk'
    return 'High Risk'


def format_match_card(match, analysis):
    return f"<div class='match-card'><div class='card-badge'>⚡ {match['competition_name']} — {match['competition_area']}</div><div style='display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;'><div><strong>{match['home_name']}</strong><br><span style='color:#64748b;font-size:13px'>{match['utc_datetime']}</span></div><div style='text-align:center'><span style='font-size:12px;color:#64748b'>VS</span><br><strong style='font-size:18px'>{match['away_name']}</strong></div><div style='text-align:right'><span style='font-size:12px;color:#64748b'>{match['status']}</span><br><span style='font-size:12px;color:#475569'>{match['venue']}</span></div></div><div class='stat-grid'><div class='stat-item'><div class='stat-label'>Over 2.5</div><div class='stat-value'>{analysis['thresholds'][2.5]:.1f}%</div></div><div class='stat-item'><div class='stat-label'>BTTS</div><div class='stat-value'>{analysis['btts_prob']:.1f}%</div></div><div class='stat-item'><div class='stat-label'>Confidence</div><div class='stat-value'>{analysis['confidence']}%</div></div><div class='stat-item'><div class='stat-label'>Recommandation</div><div class='stat-value'>{build_recommendation_badge(analysis['recommendation'])}</div></div></div></div>"


def fetch_image_bytes(url: str, timeout: int = 6) -> Optional[bytes]:
    if not url:
        return None
    try:
        r = requests.get(url, timeout=timeout)
        if r.status_code == 200:
            return r.content
    except Exception:
        return None
    return None


def generate_export_icon(size: int = 64, color: str = "#2563eb") -> Optional[bytes]:
    """Return a small colored PNG export icon as bytes (circle with arrow)."""
    if Image is None:
        return None
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # circle
    r = size // 2
    draw.ellipse([(0, 0), (size - 1, size - 1)], fill=color)
    # arrow (simple triangle + stem)
    stem_w = size // 10
    stem_h = size // 3
    cx = size // 2
    # stem
    draw.rectangle([(cx - stem_w // 2, size // 3), (cx + stem_w // 2, size // 3 + stem_h)], fill=(255, 255, 255, 255))
    # triangle
    tri = [(cx - size // 8, size // 3 + stem_h), (cx + size // 8, size // 3 + stem_h), (cx, size // 3 + stem_h + size // 8)]
    draw.polygon(tri, fill=(255, 255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# --- Simple skeleton CSS for shimmer loading ---
SKELETON_CSS = '''
<style>
.skeleton-row{display:flex;gap:12px;flex-wrap:wrap}
.skeleton-card{width:100%;max-width:600px;background:linear-gradient(90deg,#f3f4f6 25%, #e6e7e9 37%, #f3f4f6 63%);background-size:400% 100%;animation:shimmer 1.2s linear infinite;border-radius:8px;padding:12px;margin-bottom:8px}
.skeleton-line{height:12px;background:#e2e8f0;border-radius:6px;margin-bottom:8px;width:80%}
.skeleton-line.short{width:40%}
@keyframes shimmer{0%{background-position:200% 0}100%{background-position:-200% 0}}
</style>
'''


# Background live updater controls and cache helpers
_LIVE_UPDATER_LOCK = threading.Lock()
_LIVE_UPDATER_THREAD = None
_LIVE_LAST_RUN = None

def _write_live_cache(data):
    try:
        p = CACHE_DIR / 'live_cache.json'
        with p.open('w', encoding='utf8') as f:
            json.dump({'fetched_at': datetime.utcnow().isoformat(), 'data': data}, f)
    except Exception as e:
        api_log(f"Failed to write live cache: {e}")

def _read_live_cache(max_age_seconds=300):
    try:
        p = CACHE_DIR / 'live_cache.json'
        if not p.exists():
            return None
        with p.open('r', encoding='utf8') as f:
            obj = json.load(f)
        return obj.get('data')
    except Exception:
        return None

def _fetch_live_and_cache():
    """Attempt to fetch live fixtures from SportMonks or Football-Data and cache them."""
    try:
        live = None
        # Prefer SportMonks when available
        # use configured SportMonks key from code/env only (no UI override)
        sm_key = SPORTMONKS_KEY or os.getenv('SPORTMONKS_API_KEY')
        if sm_key:
            try:
                lm = get_fixtures_sm(status='live', limit=200)
                if lm:
                    live = lm
            except Exception:
                live = None
        # Fallback to football-data
        if not live:
            try:
                data_live = safe_get_json(f"{FD_BASE}/matches", {"status": "LIVE"})
                if isinstance(data_live, dict):
                    live = data_live.get('matches', [])
            except Exception:
                live = None
        if live:
            _write_live_cache(live)
            return live
    except Exception as e:
        api_log(f"Live fetch error: {e}")
    return None

def start_live_updater(interval_sec: int = 30):
    """Start a daemon thread that periodically fetches live data into cache."""
    global _LIVE_UPDATER_THREAD, _LIVE_LAST_RUN
    if _LIVE_UPDATER_THREAD and _LIVE_UPDATER_THREAD.is_alive():
        return

    def _runner():
        while True:
            try:
                with _LIVE_UPDATER_LOCK:
                    _fetch_live_and_cache()
                    _LIVE_LAST_RUN = datetime.utcnow()
            except Exception as e:
                api_log(f"Live updater loop error: {e}")
            time.sleep(max(10, int(interval_sec)))

    t = threading.Thread(target=_runner, daemon=True)
    _LIVE_UPDATER_THREAD = t
    t.start()



def get_export_svg_data_uri(size: int = 56, color: str = "#2563eb") -> str:
        """Return a data URI for a simple circular export SVG so the icon always displays."""
        # simple circle with down-arrow
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 64 64">
    <defs>
        <style> .c{{fill:{color};}} .w{{fill:#ffffff;}} </style>
    </defs>
    <circle class="c" cx="32" cy="32" r="32" />
    <rect x="29" y="18" width="6" height="20" class="w" rx="2"/>
    <polygon points="20,32 32,46 44,32" class="w"/>
</svg>'''
        # URL-encode minimal characters
        svg_escaped = svg.replace('#', '%23').replace('\n', '')
        return f"data:image/svg+xml;utf8,{svg_escaped}"


def generate_prediction_pdf(home_name: str, away_name: str, home_logo_url: Optional[str], away_logo_url: Optional[str],
                            summary_lines: list, stats_left: list, stats_right: list, extra_notes: list) -> Optional[bytes]:
    """Create a clean, professional PDF summary of the prediction and return bytes.

    If reportlab is not installed, returns None.
    """
    if not PDF_LIB_AVAILABLE:
        return None

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4

    # Header
    header_h = 90
    c.setFillColor(colors.HexColor("#0ea5a4"))
    c.rect(0, h - header_h, w, header_h, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(40, h - 54, f"{home_name}  vs  {away_name}")
    c.setFont("Helvetica", 10)
    c.drawString(40, h - 72, datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"))

    # Logos
    try:
        x_left = 40
        y_logos = h - header_h - 20
        if home_logo_url:
            hb = fetch_image_bytes(home_logo_url)
            if hb:
                img = ImageReader(io.BytesIO(hb))
                c.drawImage(img, x_left, y_logos - 60, width=60, height=60, mask='auto')
        if away_logo_url:
            ab = fetch_image_bytes(away_logo_url)
            if ab:
                img2 = ImageReader(io.BytesIO(ab))
                c.drawImage(img2, w - 100, y_logos - 60, width=60, height=60, mask='auto')
    except Exception:
        pass

    # Summary box
    text_y = h - header_h - 90
    c.setFont("Helvetica-Bold", 12)
    c.setFillColor(colors.HexColor("#0f172a"))
    c.drawString(40, text_y, "Résumé")
    c.setFont("Helvetica", 10)
    ty = text_y - 18
    for line in summary_lines:
        c.drawString(44, ty, line)
        ty -= 14

    # Stats columns
    left_x = 40
    right_x = w / 2 + 10
    sy = ty - 8
    c.setFont("Helvetica-Bold", 11)
    c.drawString(left_x, sy, home_name)
    c.drawString(right_x, sy, away_name)
    c.setFont("Helvetica", 10)
    sy -= 16
    for l in stats_left:
        c.drawString(left_x, sy, l)
        sy -= 12

    sy = text_y - 34
    for r in stats_right:
        c.drawString(right_x, sy, r)
        sy -= 12

    # Extra notes
    yn = min(sy, 120)
    c.setFont("Helvetica-Oblique", 9)
    for i, ln in enumerate(extra_notes):
        c.drawString(40, yn - i * 12, ln)

    c.showPage()
    c.save()
    buf.seek(0)
    return buf.read()

# -----------------------------------
# UI INPUT
# -----------------------------------

def country_code_to_emoji(code: str):
    if not code or len(code) != 2:
        return ""
    try:
        return chr(ord(code[0].upper()) + 127397) + chr(ord(code[1].upper()) + 127397)
    except Exception:
        return ""


def format_competition_label(comp):
    area = comp.get("area") or ""
    area_code = comp.get("area_code") or ""
    flag = country_code_to_emoji(area_code) if isinstance(area_code, str) and len(area_code) == 2 else ""
    name = comp.get("name") or ""
    if area:
        return f"{flag} {name} — {area}"
    return f"{flag} {name}"


def get_competition_summary(comp):
    return comp.get("area") or comp.get("code") or "International"

competitions = get_competitions_fd()
comp_display_list = []
comp_map = {}
for comp in competitions:
    display = format_competition_label(comp)
    comp_display_list.append(display)
    comp_map[display] = comp
comp_display_list = sorted(comp_display_list)
# Insert a default placeholder at top for better UX
default_placeholder = "🏆 Sélectionnez une compétition"
if default_placeholder not in comp_display_list:
    comp_display_list.insert(0, default_placeholder)
    comp_map[default_placeholder] = {}

matches_today = get_matches_today(limit=8)
if matches_today:
    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    st.markdown("<div class='analysis-header'><div><div class='title'>🔥 MATCHS DU JOUR</div><div class='subtitle'>Découvre les rencontres disponibles aujourd'hui avec analyse rapide et remplissage automatique.</div></div></div>", unsafe_allow_html=True)
    for index, match in enumerate(matches_today):
        cols = st.columns([1, 5, 1])
        with cols[0]:
            if match.get('home_logo'):
                st.image(match['home_logo'], width=60)
            else:
                st.write(" ")
        with cols[1]:
            st.markdown(f"<div class='match-card'><div class='card-badge'>🏟️ {match['competition_label']}</div><div style='display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap'><div><strong>{match['home_name']}</strong><br><span style='font-size:12px;color:#475569'>{match['utc_datetime']} · {match['venue']}</span></div><div style='text-align:center'><strong style='font-size:18px'>VS</strong><br><span style='font-size:12px;color:#64748b'>{match['status']}</span></div><div style='text-align:right'><strong>{match['away_name']}</strong><br><span style='font-size:12px;color:#475569'>{match['competition_area']}</span></div></div></div>", unsafe_allow_html=True)
        with cols[2]:
            if st.button("⚡ Analyse Rapide", key=f"quick_fill_{index}"):
                st.session_state['home_comp_choice'] = match['competition_label']
                st.session_state['away_comp_choice'] = match['competition_label']
                st.session_state['home_team_choice'] = match['home_name']
                st.session_state['away_team_choice'] = match['away_name']
                st.experimental_rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    # --- LIVE MATCHES SECTION (appears before predictions) ---
    live_matches = []
    try:
        # try SportMonks live first
        lm = get_live_fixtures_sm(limit=8)
        if lm:
            live_matches = lm
    except Exception:
        live_matches = []

    # fallback to football-data.org live matches
    if not live_matches:
        try:
            data_live = safe_get_json(f"{FD_BASE}/matches", {"status": "LIVE"})
            if isinstance(data_live, dict):
                raw_live = data_live.get('matches', [])
                live_matches = raw_live[:8]
        except Exception:
            live_matches = []

    if live_matches:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("<div class='analysis-header'><div><div class='title' style='color:#ef4444'>🔴 LIVE MATCHES</div><div class='subtitle'>Suivez les rencontres en direct et leurs événements clés.</div></div></div>", unsafe_allow_html=True)
        # Auto-refresh controls for live data
        try:
            auto_refresh = st.checkbox('Auto-refresh LIVE (safe polling)', value=True, key='live_auto_refresh')
            interval = st.slider('Refresh interval (seconds)', min_value=15, max_value=300, value=30, step=5, key='live_refresh_interval')
        except Exception:
            auto_refresh = True
            interval = 30
        if auto_refresh:
            try:
                start_live_updater(interval_sec=interval)
            except Exception:
                pass
        # show last update
        try:
            if _LIVE_LAST_RUN:
                st.markdown(f"<div style='font-size:12px;color:#64748b'>Dernière mise à jour: {_LIVE_LAST_RUN.strftime('%H:%M:%S UTC')}</div>", unsafe_allow_html=True)
        except Exception:
            pass
        for i, lm in enumerate(live_matches):
            # normalize fields for sportmonks vs football-data
            try:
                if isinstance(lm, dict) and lm.get('score') is None and lm.get('time') is None and lm.get('fixture_id'):
                    # sportmonks structure
                    home_name = lm.get('localTeam', {}).get('data', {}).get('name') if lm.get('localTeam') else lm.get('localteam', {}).get('name')
                    away_name = lm.get('visitorTeam', {}).get('data', {}).get('name') if lm.get('visitorTeam') else lm.get('visitorteam', {}).get('name')
                    status = lm.get('status') or 'LIVE'
                    minute = lm.get('time', {}).get('minute') if lm.get('time') else ''
                    score_home = lm.get('scores', {}).get('localteam_score') if lm.get('scores') else lm.get('score', {}).get('fullTime', {}).get('home')
                    score_away = lm.get('scores', {}).get('visitorteam_score') if lm.get('scores') else lm.get('score', {}).get('fullTime', {}).get('away')
                    comp = lm.get('league', {}).get('data', {}).get('name') if lm.get('league') else lm.get('competition', {}).get('name')
                else:
                    # football-data structure
                    home_name = lm.get('homeTeam', {}).get('name') or lm.get('home_name')
                    away_name = lm.get('awayTeam', {}).get('name') or lm.get('away_name')
                    status = lm.get('status') or 'LIVE'
                    minute = lm.get('minute') or ''
                    score_home = lm.get('score', {}).get('fullTime', {}).get('home')
                    score_away = lm.get('score', {}).get('fullTime', {}).get('away')
                    comp = lm.get('competition', {}).get('name') or lm.get('competition_name')
            except Exception:
                continue

            badge = '<span class="card-badge pill-red">LIVE</span>'
            st.markdown(f"<div class='match-card' style='border-left:4px solid #ef4444'><div style='display:flex;justify-content:space-between;align-items:center'><div><strong>{home_name}</strong> vs <strong>{away_name}</strong><br><span style='font-size:12px;color:#64748b'>{comp} · {status} {minute}</span></div><div style='text-align:right'>{badge}<br><div style='font-size:20px;font-weight:800'>{score_home or 0}-{score_away or 0}</div></div></div></div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        # inject JS auto-refresh if user enabled sidebar auto-refresh (non-blocking)
        try:
            if st.session_state.get('auto_refresh'):
                interval_js = max(15, int(st.session_state.get('refresh_interval', 30)))
                st.markdown(f"<script>setTimeout(()=>location.reload(), {interval_js * 1000});</script>", unsafe_allow_html=True)
        except Exception:
            pass

    # --- POPULAR MATCHES SECTION ---
    popular_leagues = ['Premier League', 'La Liga', 'Serie A', 'Bundesliga', 'Ligue 1']
    st.markdown(SKELETON_CSS, unsafe_allow_html=True)
    popular_matches = []
    try:
        # attempt SportMonks fetch for today's fixtures and filter by league name
        today = datetime.utcnow().date().isoformat()
        for league in popular_leagues:
            try:
                res = get_fixtures_sm(date_from=today, date_to=today, limit=50)
                if res:
                    # filter by league name if present in fixture
                    for r in res:
                        lname = (r.get('league', {}).get('data', {}).get('name') or r.get('competition', {}).get('name') or '').lower()
                        if league.lower() in lname:
                            popular_matches.append(r)
                    # keep per-league cap
                    popular_matches = popular_matches[:12]
            except Exception:
                continue
    except Exception:
        popular_matches = []

    # FD fallback: search today's matches and filter by competition name
    if not popular_matches:
        try:
            all_today = matches_today or get_matches_today(limit=40)
            for m in all_today:
                comp = (m.get('competition_label') or m.get('competition', {}).get('name') or '').lower()
                for league in popular_leagues:
                    if league.lower() in comp:
                        popular_matches.append(m)
                        break
            popular_matches = popular_matches[:12]
        except Exception:
            popular_matches = []

    if not popular_matches:
        # show skeleton placeholders when no data (or still loading)
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("<div class='analysis-header'><div><div class='title'>⭐ MATCHS POPULAIRES DU JOUR</div><div class='subtitle'>Les rencontres des championnats les plus suivis.</div></div></div>", unsafe_allow_html=True)
        st.markdown("<div class='skeleton-row'>" + "".join(["<div class='skeleton-card'><div class='skeleton-line'></div><div class='skeleton-line short'></div></div>" for _ in range(4)]) + "</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("<div class='analysis-header'><div><div class='title'>⭐ MATCHS POPULAIRES DU JOUR</div><div class='subtitle'>Les rencontres des championnats les plus suivis.</div></div></div>", unsafe_allow_html=True)
        for i, pm in enumerate(popular_matches):
            # reuse match display layout from matches_today
            try:
                home = pm.get('home_name') or (pm.get('localTeam') or {}).get('data', {}).get('name')
                away = pm.get('away_name') or (pm.get('visitorTeam') or {}).get('data', {}).get('name')
                comp = pm.get('competition_label') or pm.get('league', {}).get('data', {}).get('name') or pm.get('competition', {}).get('name')
                utc = pm.get('utc_datetime') or pm.get('time', {}).get('starting_at') if pm.get('time') else pm.get('date')
            except Exception:
                continue
            st.markdown(f"<div class='match-card'><div class='card-badge'>🏆 {comp}</div><div style='display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap'><div><strong>{home}</strong><br><span style='font-size:12px;color:#475569'>{utc}</span></div><div style='text-align:center'><strong style='font-size:18px'>VS</strong></div><div style='text-align:right'><strong>{away}</strong></div></div></div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    top_cards = build_top_predictions(matches_today)
    if top_cards:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("<div class='analysis-header'><div><div class='title'>🔥 TOP PRÉDICTIONS IA</div><div class='subtitle'>Les rencontres les plus prometteuses du jour selon l'IA.</div></div></div>", unsafe_allow_html=True)
        for card in top_cards:
            analysis = card['analysis']
            match = card['match']
            color_class = confidence_class(analysis['confidence'])
            st.markdown(f'''<div class='prediction-card'>
                <div class='card-badge {color_class}'>📌 {build_recommendation_badge(analysis['recommendation'])}</div>
                <div style='display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap'>
                    <div><strong>{match['home_name']} vs {match['away_name']}</strong><br><span style='font-size:12px;color:#64748b'>{match['competition_label']} · {match['utc_datetime']}</span></div>
                    <div style='text-align:right'><strong>{analysis['confidence']}%</strong><br><span style='color:#64748b;font-size:12px'>AI Confidence</span></div>
                </div>
                <div class='stat-grid'>
                    <div class='stat-item'><div class='stat-label'>Over 2.5</div><div class='stat-value'>{analysis['thresholds'][2.5]:.1f}%</div></div>
                    <div class='stat-item'><div class='stat-label'>BTTS</div><div class='stat-value'>{analysis['btts_prob']:.1f}%</div></div>
                    <div class='stat-item'><div class='stat-label'>Total Buts</div><div class='stat-value'>{analysis['total_goals_expected']:.2f}</div></div>
                    <div class='stat-item'><div class='stat-label'>Risque</div><div class='stat-value'>{build_risk_label(analysis['confidence'])}</div></div>
                </div>
            </div>''', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
    # --- LIVE MATCHES SECTION (appears before predictions) ---
    live_matches = []
    try:
        # try SportMonks live first
        lm = get_live_fixtures_sm(limit=8)
        if lm:
            live_matches = lm
    except Exception:
        live_matches = []

    # fallback to football-data.org live matches
    if not live_matches:
        try:
            data_live = safe_get_json(f"{FD_BASE}/matches", {"status": "LIVE"})
            if isinstance(data_live, dict):
                raw_live = data_live.get('matches', [])
                live_matches = raw_live[:8]
        except Exception:
            live_matches = []

    if live_matches:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("<div class='analysis-header'><div><div class='title' style='color:#ef4444'>🔴 LIVE MATCHES</div><div class='subtitle'>Suivez les rencontres en direct et leurs événements clés.</div></div></div>", unsafe_allow_html=True)
        for i, lm in enumerate(live_matches):
            # normalize fields for sportmonks vs football-data
            try:
                if isinstance(lm, dict) and lm.get('score') is None and lm.get('time') is None and lm.get('fixture_id'):
                    # sportmonks structure
                    home_name = lm.get('localTeam', {}).get('data', {}).get('name') if lm.get('localTeam') else lm.get('localteam', {}).get('name')
                    away_name = lm.get('visitorTeam', {}).get('data', {}).get('name') if lm.get('visitorTeam') else lm.get('visitorteam', {}).get('name')
                    status = lm.get('status') or 'LIVE'
                    minute = lm.get('time', {}).get('minute') if lm.get('time') else ''
                    score_home = lm.get('scores', {}).get('localteam_score') if lm.get('scores') else lm.get('score', {}).get('fullTime', {}).get('home')
                    score_away = lm.get('scores', {}).get('visitorteam_score') if lm.get('scores') else lm.get('score', {}).get('fullTime', {}).get('away')
                    comp = lm.get('league', {}).get('data', {}).get('name') if lm.get('league') else lm.get('competition', {}).get('name')
                else:
                    # football-data structure
                    home_name = lm.get('homeTeam', {}).get('name') or lm.get('home_name')
                    away_name = lm.get('awayTeam', {}).get('name') or lm.get('away_name')
                    status = lm.get('status') or 'LIVE'
                    minute = lm.get('minute') or ''
                    score_home = lm.get('score', {}).get('fullTime', {}).get('home')
                    score_away = lm.get('score', {}).get('fullTime', {}).get('away')
                    comp = lm.get('competition', {}).get('name') or lm.get('competition_name')
            except Exception:
                continue

            badge = '<span class="card-badge pill-red">LIVE</span>'
            st.markdown(f"<div class='match-card' style='border-left:4px solid #ef4444'><div style='display:flex;justify-content:space-between;align-items:center'><div><strong>{home_name}</strong> vs <strong>{away_name}</strong><br><span style='font-size:12px;color:#64748b'>{comp} · {status} {minute}</span></div><div style='text-align:right'>{badge}<br><div style='font-size:20px;font-weight:800'>{score_home or 0}-{score_away or 0}</div></div></div></div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
else:
    st.info("Aucun match du jour trouvé ou l'API ne renvoie pas de données aujourd'hui.")

if not comp_display_list:
    st.error("Impossible de récupérer la liste des compétitions depuis l'API. Vérifiez votre clé et connexion.")
    comp_display_list = []

# Note: API logs sidebar removed for production UI (no key prompts shown).

if "home_comp_choice" not in st.session_state:
    st.session_state["home_comp_choice"] = comp_display_list[0] if comp_display_list else ""
if "away_comp_choice" not in st.session_state:
    st.session_state["away_comp_choice"] = comp_display_list[1] if len(comp_display_list) > 1 else st.session_state.get("home_comp_choice", "")

with st.container():
    st.markdown(f"<div class='premium-header'><div class='premium-title'>⚽ FOOTBALL MATCH ANALYSIS</div><div class='premium-sub'>Analyse multi-compétitions | Clubs & sélections nationales</div></div>", unsafe_allow_html=True)
    col_home, col_vs, col_away = st.columns([4, 1, 4], gap="large")

    with col_home:
        home_choice = st.selectbox("Compétition équipe domicile", comp_display_list, index=comp_display_list.index(st.session_state["home_comp_choice"]) if st.session_state["home_comp_choice"] in comp_display_list else 0, key="home_comp_choice")
        home_comp = comp_map.get(home_choice, {})
        home_comp_id = home_comp.get("id") or home_comp.get("code")
        home_comp_flag = country_code_to_emoji(home_comp.get("area_code") or "")
        home_teams = []
        home_team_id_map = {}
        home_team_crest_map = {}
        if home_comp_id:
            with st.spinner("Chargement des équipes domicile..."):
                home_teams = get_teams_for_competition(home_comp_id) or []
        home_team_names = [t.get("name") for t in home_teams]
        home_team_id_map = {t.get("name"): t.get("id") for t in home_teams}
        home_team_crest_map = {t.get("name"): t.get("crestUrl") for t in home_teams}

        st.markdown("<div class='team-card'>", unsafe_allow_html=True)
        st.markdown(f"<div class='team-header'><div><div class='team-title'>ÉQUIPE DOMICILE</div><div class='team-subtitle'>Compétition indépendante</div></div><span class='badge-pill'>🏆 {home_comp.get('name') or default_placeholder}</span></div>", unsafe_allow_html=True)
        st.write(f"**Pays / zone :** {home_comp.get('area') or 'Monde'} {home_comp_flag}")
        if home_team_names:
            home_team = st.selectbox("⚽ Équipe domicile", home_team_names, index=home_team_names.index(st.session_state.get("home_team_choice")) if st.session_state.get("home_team_choice") in home_team_names else 0, key="home_team_choice")
        else:
            home_team = st.text_input("⚽ Équipe domicile (ex: PSG)", key="home_team_choice")
        if home_team and home_team in home_team_crest_map:
            logo = home_team_crest_map.get(home_team)
            if logo:
                try:
                    st.image(logo, width=92, caption="Logo club")
                except Exception:
                    pass
        st.markdown("<div class='field-note'>Chaque équipe dépend de sa compétition. Le chargement utilise un cache intelligent.</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with col_vs:
        st.markdown("<div style='display:flex;align-items:center;justify-content:center;height:100%'><div class='vs-badge'>VS</div></div>", unsafe_allow_html=True)

    with col_away:
        away_choice = st.selectbox("Compétition équipe extérieure", comp_display_list, index=comp_display_list.index(st.session_state["away_comp_choice"]) if st.session_state["away_comp_choice"] in comp_display_list else (1 if len(comp_display_list) > 1 else 0), key="away_comp_choice")
        away_comp = comp_map.get(away_choice, {})
        away_comp_id = away_comp.get("id") or away_comp.get("code")
        away_comp_flag = country_code_to_emoji(away_comp.get("area_code") or "")
        away_teams = []
        away_team_id_map = {}
        away_team_crest_map = {}
        if away_comp_id:
            with st.spinner("Chargement des équipes extérieures..."):
                away_teams = get_teams_for_competition(away_comp_id) or []
        away_team_names = [t.get("name") for t in away_teams]
        away_team_id_map = {t.get("name"): t.get("id") for t in away_teams}
        away_team_crest_map = {t.get("name"): t.get("crestUrl") for t in away_teams}

        st.markdown("<div class='team-card'>", unsafe_allow_html=True)
        st.markdown(f"<div class='team-header'><div><div class='team-title'>ÉQUIPE EXTÉRIEURE</div><div class='team-subtitle'>Compétition indépendante</div></div><span class='badge-pill'>🏆 {away_comp.get('name') or default_placeholder}</span></div>", unsafe_allow_html=True)
        st.write(f"**Pays / zone :** {away_comp.get('area') or 'Monde'} {away_comp_flag}")
        if away_team_names:
            away_team = st.selectbox("⚽ Équipe extérieure", away_team_names, index=away_team_names.index(st.session_state.get("away_team_choice")) if st.session_state.get("away_team_choice") in away_team_names else 0, key="away_team_choice")
        else:
            away_team = st.text_input("⚽ Équipe extérieure (ex: Real Madrid)", key="away_team_choice")
        if away_team and away_team in away_team_crest_map:
            logo = away_team_crest_map.get(away_team)
            if logo:
                try:
                    st.image(logo, width=92, caption="Logo club")
                except Exception:
                    pass
        st.markdown("<div class='field-note'>Choisissez une compétition, puis sélectionnez directement l’équipe associée.</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='field-note'>Utilisez les compétitions mondiales et nationales pour comparer des clubs et sélections indépendants.</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

# -----------------------------------
# BUTTON
# -----------------------------------

# Premium toggle (keeps legacy behavior intact)
premium_mode = st.checkbox("Activer l'analyse Premium (Geomancie + Fusion)", value=False, key="premium_mode")

if st.button("🔍 ANALYSER LE MATCH"):

    if home_team and away_team:

        with st.spinner("Analyse en cours..."):
            home_id = home_team_id_map.get(home_team)
            away_id = away_team_id_map.get(away_team)
            home_stats = None
            away_stats = None

            if home_id and home_comp_id:
                home_stats = get_team_stats_by_id(home_id, home_comp_id)
            if not home_stats and home_comp_id:
                home_stats = get_team_stats_fd(home_team, home_comp_id)

            if away_id and away_comp_id:
                away_stats = get_team_stats_by_id(away_id, away_comp_id)
            if not away_stats and away_comp_id:
                away_stats = get_team_stats_fd(away_team, away_comp_id)

            same_competition = bool(home_comp_id and away_comp_id and str(home_comp_id) == str(away_comp_id))
            h2h = None
            if same_competition and home_id and away_id:
                h2h = get_head_to_head(home_comp_id, home_id, away_id)

        # ❌ ERREUR API OU EQUIPE
        if not home_stats:
            st.error(f"❌ Équipe domicile introuvable : {home_team}")

        elif not away_stats:
            st.error(f"❌ Équipe extérieure introuvable : {away_team}")

        else:

            # extract stats dicts
            if isinstance(home_stats, dict):
                home_attack = home_stats.get("attack")
                home_name = home_stats.get("name") or home_team
            else:
                home_attack = home_stats[0]
                home_name = home_team

            if isinstance(away_stats, dict):
                away_attack = away_stats.get("attack")
                away_name = away_stats.get("name") or away_team
            else:
                away_attack = away_stats[0]
                away_name = away_team

            results = calculate_probabilities(home_attack, away_attack)

            display_home = f"{home_name}"
            display_away = f"{away_name}"

            probs, home_dist, away_dist = full_score_distribution(home_attack, away_attack, max_goals=6)
            oneXtwo = compute_1x2(probs)
            thresholds, _, _, _ = compute_threshold_probabilities(home_attack, away_attack)
            btts_prob = compute_btts(probs)
            sim_results, sim_avg_home, sim_avg_away = simulate_match(home_attack, away_attack, sims=3000)
            xg_home = estimate_xg_proxy(home_attack, away_attack)
            xg_away = estimate_xg_proxy(away_attack, home_attack)
            home_form = get_team_form(home_id, home_comp_id) if home_id else None
            away_form = get_team_form(away_id, away_comp_id) if away_id else None
            analysis = analyze_match_advanced(home_attack, away_attack, home_form, away_form, h2h, home_stats, away_stats)

            # --- Premium: Geomancy + Fusion (non-destructive, optional) ---
            geom_res = None
            fusion_res = None
            match_dt = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
            if st.session_state.get('premium_mode'):
                try:
                    geom_res = geomancy_prediction_engine(match_dt, display_home, display_away)
                except Exception:
                    geom_res = None

                try:
                    stat_for_fuse = dict(analysis)
                    stat_for_fuse['score_exact'] = analysis.get('score_exact')
                    stat_for_fuse['home_name'] = display_home
                    stat_for_fuse['away_name'] = display_away
                    fusion_res = fuse_predictions(stat_for_fuse, geom_res or {}, weight_geomancy=0.15)
                except Exception:
                    fusion_res = None

            # Render three modern cards: Statistical (existing), Geomancy (premium), Fusion (premium)
            card_html = ""
            # Statistical card (reuse analysis)
            stat_score_display = analysis.get('score_exact')
            local_pred_overunder = "Over 2.5" if thresholds[2.5] > 50 else "Under 2.5"
            local_pred_btts = "Oui" if btts_prob > 50 else "Non"
            stat_card = (
                f"<div class='prediction-card' style='animation:pop .35s ease'>"
                f"<div class='card-badge'>🤖 STATISTICAL</div>"
                f"<div style='display:flex;justify-content:space-between;align-items:center'>"
                f"<div><strong>{display_home} vs {display_away}</strong>"
                f"<div style='color:#64748b;font-size:12px'>{home_comp.get('name')} · {match_dt}</div></div>"
                f"<div style='text-align:right'><div style='font-weight:800'>{analysis['confidence']}%</div>"
                f"<div style='font-size:12px;color:#64748b'>AI Confidence</div></div></div>"
                f"<div class='stat-grid'>"
                f"<div class='stat-item'><div class='stat-label'>Score exact probable</div><div class='stat-value'>{stat_score_display}</div></div>"
                f"<div class='stat-item'><div class='stat-label'>Victoire probable</div><div class='stat-value'>{max(oneXtwo, key=oneXtwo.get).upper()} ({oneXtwo[max(oneXtwo, key=oneXtwo.get)]:.1f}%)</div></div>"
                f"<div class='stat-item'><div class='stat-label'>Over/Under</div><div class='stat-value'>{local_pred_overunder}</div></div>"
                f"<div class='stat-item'><div class='stat-label'>BTTS</div><div class='stat-value'>{local_pred_btts} ({btts_prob:.1f}%)</div></div>"
                f"</div></div>"
            )
            card_html += stat_card

            # Geomancy card
            if geom_res:
                geom_card = (
                    f"<div class='prediction-card' style='animation:float .6s ease'>"
                    f"<div class='card-badge' style='background:linear-gradient(90deg,#7c3aed,#06b6d4);color:white'>🔮 GEOMANCIE</div>"
                    f"<div style='display:flex;justify-content:space-between;align-items:center'>"
                    f"<div><strong>Mystic Score: {geom_res['mystic_score']}</strong>"
                    f"<div style='color:#64748b;font-size:12px'>Figure: {geom_res['figure']} · Énergie: {geom_res['energy']}</div></div>"
                    f"<div style='text-align:right'><div style='font-weight:800'>{geom_res['confidence']}%</div>"
                    f"<div style='font-size:12px;color:#64748b'>Geomancy Confidence</div></div></div>"
                    f"<div class='stat-grid'>"
                    f"<div class='stat-item'><div class='stat-label'>Équipe favorisée</div><div class='stat-value'>{geom_res['favored']}</div></div>"
                    f"<div class='stat-item'><div class='stat-label'>Énergie dominante</div><div class='stat-value'>{geom_res['energy']}</div></div>"
                    f"<div class='stat-item'><div class='stat-label'>Niveau de risque</div><div class='stat-value'>{geom_res['risk']}</div></div>"
                    f"<div class='stat-item'><div class='stat-label'>Figure géomantique</div><div class='stat-value'>#{geom_res['figure']}</div></div>"
                    f"</div></div>"
                )
                card_html += geom_card

            # Fusion card
            if fusion_res:
                fusion_card = f"<div class='prediction-card' style='animation:glow .45s ease'><div class='card-badge pill-green'>✨ FUSION</div><div style='display:flex;justify-content:space-between;align-items:center'><div><strong>Prediction Finale: {fusion_res['final_score']}</strong><div style='color:#64748b;font-size:12px'>{fusion_res['scenario']}</div></div><div style='text-align:right'><div style='font-weight:800'>{fusion_res['global_confidence']}%</div><div style='font-size:12px;color:#64748b'>Confiance Globale</div></div></div><div class='stat-grid'><div class='stat-item'><div class='stat-label'>Prédiction finale</div><div class='stat-value'>{fusion_res['final_outcome'].upper()}</div></div><div class='stat-item'><div class='stat-label'>Risque pari</div><div class='stat-value'>{fusion_res['bet_risk']}</div></div><div class='stat-item'><div class='stat-label'>Recommandation</div><div class='stat-value'>{fusion_res['recommendation']}</div></div><div class='stat-item'><div class='stat-label'>Score synthèse</div><div class='stat-value'>{fusion_res['final_score']}</div></div></div></div>"
                card_html += fusion_card

            # output cards in a responsive row
            try:
                st.markdown("<div class='glass-card'><div style='display:flex;gap:12px;flex-wrap:wrap'>" + card_html + "</div></div>", unsafe_allow_html=True)
            except Exception:
                pass

            top_score = results[0][0]
            exact_score = top_score
            double_options = {
                '1X': oneXtwo['home'] + oneXtwo['draw'],
                'X2': oneXtwo['away'] + oneXtwo['draw'],
                '12': oneXtwo['home'] + oneXtwo['away'],
            }
            best_double = max(double_options, key=double_options.get)
            best_double_value = double_options[best_double]
            prediction_1X2 = max(oneXtwo, key=oneXtwo.get)
            prediction_overunder = "Over 2.5" if thresholds[2.5] > 50 else "Under 2.5"
            prediction_btts = "Oui" if btts_prob > 50 else "Non"
            ou25 = {'over': thresholds[2.5], 'under': 100 - thresholds[2.5]}

            st.success(f"Analyse : {display_home} vs {display_away}")
            st.markdown(f"<div class='confidence-pill {analysis['confidence_class']}'>🔥 AI Confidence : {analysis['confidence']}%</div>", unsafe_allow_html=True)

            st.subheader("📊 Analyse Générale")
            st.markdown(f"<div class='analysis-card'><div class='analysis-header'><div><strong>{display_home}</strong> vs <strong>{display_away}</strong></div><div class='analysis-tag'>{analysis['recommendation_label']} · {analysis['match_flow']} · Intensité offensive {analysis['offense_intensity']}%</div></div><div class='stat-grid'><div class='stat-item'><div class='stat-label'>Score exact IA</div><div class='stat-value'>{exact_score[0]}-{exact_score[1]}</div></div><div class='stat-item'><div class='stat-label'>Double chance</div><div class='stat-value'>{best_double} {best_double_value:.1f}%</div></div><div class='stat-item'><div class='stat-label'>1X2</div><div class='stat-value'>{prediction_1X2.upper()} ({oneXtwo[prediction_1X2]:.1f}%)</div></div><div class='stat-item'><div class='stat-label'>AI Recommendation</div><div class='stat-value'>{build_recommendation_badge(analysis['recommendation'])}</div></div></div></div>", unsafe_allow_html=True)

            st.subheader("📈 Statistiques IA Avancées")
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Over 2.5", f"{thresholds[2.5]:.1f}%")
            col2.metric("Over 3.5", f"{thresholds[3.5]:.1f}%")
            col3.metric("BTTS", f"{btts_prob:.1f}%")
            col4.metric("Clean sheet Domicile", f"{analysis['clean_sheet_home']:.1f}%")

            col5, col6, col7, col8 = st.columns(4)
            col5.metric("Total buts attendus", f"{analysis['total_goals_expected']:.2f}")
            col6.metric("Buts 1ère mi-temps", f"{analysis['first_goal_home']:.1f}%")
            col7.metric("Buts 2ème mi-temps", f"{100 - analysis['first_goal_home']:.1f}%")
            col8.metric("Upset Risk", f"{analysis['upset_risk']:.0f}%")

            st.subheader("🎯 Paris Recommandés")
            st.write(f"- {analysis['best_over']} (Probabilité {thresholds[2.5]:.1f}%)")
            st.write(f"- {analysis['best_btts']} (Probabilité {btts_prob:.1f}%)")
            st.write(f"- {build_recommendation_badge(analysis['recommendation'])} pour ce match")
            st.write(f"- Total attendu de buts : {analysis['total_goals_expected']:.2f}")

            st.subheader("⚠️ Niveau de Risque")
            st.write(f"{build_risk_label(analysis['confidence'])} · Confiance IA {analysis['confidence']}%")

            st.subheader("📌 Résumé & Décision Finale")
            st.write(f"**Score exact recommandé:** `{exact_score[0]}-{exact_score[1]}`")
            st.write(f"**Pronostic 1X2:** {prediction_1X2.upper()} ({oneXtwo[prediction_1X2]:.1f}%)")
            st.write(f"**Over/Under 2.5:** {prediction_overunder} (Over: {thresholds[2.5]:.1f}%, Under: {100 - thresholds[2.5]:.1f}%)")
            st.write(f"**BTTS:** {prediction_btts} ({btts_prob:.1f}%)")
            st.write(f"**xG (est.) :** {xg_home:.2f} vs {xg_away:.2f} (proxy)")

            st.subheader("🔎 Probabilités détaillées")
            # Show top exact scores combining Poisson and simulation
            top_scores = top_exact_scores_from_models(home_attack, away_attack, sim_results=sim_results, probs=probs, n=8)
            st.write("Top scores (combined %):")
            for score, p in top_scores:
                st.write(f"{score}: {p:.2f}%")

            st.write("")
            st.write("--")

            st.subheader("📈 Simulation Monte-Carlo")
            st.write(f"But moyen (sim) : {sim_avg_home:.2f} - {sim_avg_away:.2f}")

            st.subheader("🔥 Forme récente")
            st.write(f"{display_home}: {', '.join(home_form) if home_form else 'N/A'}")
            st.write(f"{display_away}: {', '.join(away_form) if away_form else 'N/A'}")

            # Team detailed stats
            st.subheader("📊 Statistiques équipes")
            colh, cola = st.columns(2)
            with colh:
                st.write(f"**{display_home}**")
                if isinstance(home_stats, dict):
                    st.write(f"Matches joués: {home_stats.get('matches')}")
                    st.write(f"Buts marqués: {home_stats.get('goals_for')}")
                    st.write(f"Buts encaissés: {home_stats.get('goals_against')}")
                    st.write(f"But par match (moy): {home_stats.get('attack'):.2f}")
                    st.write(f"BTTS (%): {home_stats.get('btts_rate'):.1f}%")
                else:
                    st.write("Stats détaillées non disponibles")
            with cola:
                st.write(f"**{display_away}**")
                if isinstance(away_stats, dict):
                    st.write(f"Matches joués: {away_stats.get('matches')}")
                    st.write(f"Buts marqués: {away_stats.get('goals_for')}")
                    st.write(f"Buts encaissés: {away_stats.get('goals_against')}")
                    st.write(f"But par match (moy): {away_stats.get('attack'):.2f}")
                    st.write(f"BTTS (%): {away_stats.get('btts_rate'):.1f}%")
                else:
                    st.write("Stats détaillées non disponibles")

            # Head-to-head
            if same_competition and h2h and h2h.get('count', 0) > 0:
                st.subheader("⚔️ Rencontres directes")
                st.write(f"Nombre de rencontres: {h2h.get('count')}")
                st.write(f"Score cumulé: {h2h.get('home_goals')} - {h2h.get('away_goals')}")
                st.write(f"BTTS dans ces rencontres: {h2h.get('btts')}")
                st.write(f"Résultats: {h2h.get('home_wins')} victoires domicile, {h2h.get('away_wins')} victoires extérieur, {h2h.get('draws')} nuls")
            elif same_competition:
                st.info("Aucune rencontre directe disponible pour ces équipes dans la compétition sélectionnée.")
            else:
                st.info("Rencontres directes non disponibles pour deux compétitions différentes.")

            st.markdown("---")
            st.subheader("📥 Exporter la prédiction")

            summary_lines = []
            summary_lines.append(f"{display_home} ({home_comp.get('name')}) vs {display_away} ({away_comp.get('name')})")
            summary_lines.append(f"Score exact recommandé: {exact_score}")
            summary_lines.append(f"Pronostic 1X2: {prediction_1X2.upper()} ({oneXtwo[prediction_1X2]:.1f}%)")
            summary_lines.append(f"Over/Under 2.5: {prediction_overunder} (Over {ou25.get('over'):.1f}% / Under {ou25.get('under'):.1f}%)")
            summary_lines.append(f"BTTS: {prediction_btts} ({btts_prob:.1f}%)")

            stats_left = []
            stats_right = []
            if isinstance(home_stats, dict):
                stats_left.append(f"Matches: {home_stats.get('matches')}")
                stats_left.append(f"Buts: {home_stats.get('goals_for')}")
                stats_left.append(f"But/match: {home_stats.get('attack'):.2f}")
                stats_left.append(f"BTTS: {home_stats.get('btts_rate'):.1f}%")
            if isinstance(away_stats, dict):
                stats_right.append(f"Matches: {away_stats.get('matches')}")
                stats_right.append(f"Buts: {away_stats.get('goals_for')}")
                stats_right.append(f"But/match: {away_stats.get('attack'):.2f}")
                stats_right.append(f"BTTS: {away_stats.get('btts_rate'):.1f}%")

            extra_notes = ["Généré par Football Prediction AI", "Modèle: Poisson | Simulation Monte-Carlo"]
            pdf_bytes = None
            if PDF_LIB_AVAILABLE:
                try:
                    pdf_bytes = generate_prediction_pdf(display_home, display_away, home_team_crest_map.get(home_team), away_team_crest_map.get(away_team), summary_lines, stats_left, stats_right, extra_notes)
                except Exception:
                    pdf_bytes = None

            if not PDF_LIB_AVAILABLE or pdf_bytes is None:
                st.warning("L'export PDF n'a pas pu être généré. Un fichier texte contenant la synthèse sera proposé en remplacement.")

            icon_bytes = None
            try:
                if 'generate_export_icon' in globals():
                    icon_bytes = generate_export_icon()
            except Exception:
                icon_bytes = None
            svg_uri = get_export_svg_data_uri(size=56, color="#2563eb")
            c1, c2 = st.columns([1, 5])
            with c1:
                if icon_bytes:
                    try:
                        st.image(icon_bytes, width=56)
                    except Exception:
                        st.markdown(f'<img src="{svg_uri}" width="56"/>', unsafe_allow_html=True)
                else:
                    st.markdown(f'<img src="{svg_uri}" width="56"/>', unsafe_allow_html=True)
            with c2:
                text_lines = []
                text_lines.append(f"{display_home} vs {display_away} — Prédiction")
                text_lines.append("")
                text_lines.extend(summary_lines)
                text_lines.append("")
                text_lines.append("Stats Équipe Domicile:")
                text_lines.extend(stats_left if stats_left else ["N/A"])
                text_lines.append("")
                text_lines.append("Stats Équipe Extérieure:")
                text_lines.extend(stats_right if stats_right else ["N/A"])
                text_lines.append("")
                text_lines.extend(extra_notes)
                text_content = "\n".join(text_lines)

                if pdf_bytes:
                    st.download_button(label="📤 Exporter en PDF", data=pdf_bytes, file_name=f"{display_home}_vs_{display_away}_prediction.pdf", mime='application/pdf')
                else:
                    if st.button("📤 Exporter en PDF"):
                        st.info("L'export PDF n'est pas disponible ici. Installez 'reportlab' et 'Pillow' (pip install reportlab pillow).")

    else:
        st.error("Veuillez remplir les deux équipes")

# Footer (toujours affiché)
st.markdown("""
<div class="app-footer">
  <p>tout les droits reserver Football ia Analyse by TAKOU CYRILLE version 1.0 copy right 2026</p>
</div>
""", unsafe_allow_html=True)
