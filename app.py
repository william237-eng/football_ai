import streamlit as st
import requests
from scipy.stats import poisson
from datetime import datetime
import functools
from requests.exceptions import RequestException
import difflib
import unicodedata
import io
from typing import Optional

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

# -----------------------------------
# 🔑 API CONFIG (RAPIDAPI CORRECT)
# -----------------------------------

API_KEY = "83901cc6068048d7b248c680b67921c3"

HEADERS = {
    "X-Auth-Token": API_KEY
}
REQUEST_TIMEOUT = 8  # seconds for each HTTP call

# football-data.org config
FD_API_KEY = API_KEY
FD_HEADERS = {"X-Auth-Token": FD_API_KEY}
FD_BASE = "https://api.football-data.org/v4"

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
.stSelectbox div[data-baseweb="select"]{border-radius:10px}
.stButton>button{background:linear-gradient(90deg,var(--accent),var(--accent-2));border:none;color:white;padding:10px 14px;border-radius:10px}

/* Export icon area styling */
.export-icon{display:flex;align-items:center;gap:12px}

/* Responsive rules for small screens */
@media (max-width:720px){
  .title{font-size:20px}
  .logo{width:52px;height:52px;font-size:22px}
  .app-container{margin:8px;padding:10px}
  .app-header{gap:10px}
  .inputs-row{flex-direction:column}
  .input-col{min-width:unset;width:100%}
  .stButton>button{width:100%;padding:12px}
  .card{padding:14px}
}

/* Tweak very small screens */
@media (max-width:380px){
  .title{font-size:18px}
  .subtitle{font-size:12px}
}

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

# -----------------------------------
# GET TEAM STATS
# -----------------------------------

@functools.lru_cache(maxsize=128)
def get_competitions_fd():
    """Return a list of competitions (dicts) filtered for leagues/cups."""
    try:
        obj = requests.get(f"{FD_BASE}/competitions", headers=FD_HEADERS, timeout=REQUEST_TIMEOUT)
        data = obj.json()
    except RequestException:
        return []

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
    return result


@functools.lru_cache(maxsize=256)
def get_teams_for_competition(comp_id):
    try:
        obj = requests.get(f"{FD_BASE}/competitions/{comp_id}/teams", headers=FD_HEADERS, timeout=REQUEST_TIMEOUT)
    except RequestException:
        return []

    if obj.status_code != 200:
        # non-OK (403, 429, 404, etc.) -> no teams
        return []

    try:
        data = obj.json()
    except Exception:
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
    return result


def get_team_stats_by_id(team_id: int, comp_id: int):
    """Compute attack/defense averages from finished matches for the given competition."""
    try:
        obj = requests.get(f"{FD_BASE}/teams/{team_id}/matches?competitions={comp_id}&status=FINISHED", headers=FD_HEADERS, timeout=REQUEST_TIMEOUT)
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


def simulate_match(home_attack, away_attack, sims=5000):
    """Monte-Carlo simulate matches using Poisson sampling; returns empirical distributions."""
    results = {}
    home_goals = []
    away_goals = []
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
        obj = requests.get(f"{FD_BASE}/teams/{team_id}/matches", headers=FD_HEADERS, params=params, timeout=REQUEST_TIMEOUT)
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
        teams_obj = requests.get(f"{FD_BASE}/competitions/{competition_code}/teams", headers=FD_HEADERS, timeout=REQUEST_TIMEOUT)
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
        matches_obj = requests.get(f"{FD_BASE}/teams/{team_id}/matches?competitions={competition_code}&status=FINISHED", headers=FD_HEADERS, timeout=REQUEST_TIMEOUT)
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
        obj = requests.get(f"{FD_BASE}/competitions/{comp_id}/matches?status=FINISHED", headers=FD_HEADERS, timeout=REQUEST_TIMEOUT)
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

# Sélection de compétition (récupérée depuis football-data.org)
competitions = get_competitions_fd()
if not competitions:
    st.error("Impossible de récupérer la liste des compétitions depuis l'API. Vérifiez votre clé et connexion.")

def country_code_to_emoji(code: str):
    if not code or len(code) != 2:
        return ""
    try:
        return chr(ord(code[0].upper()) + 127397) + chr(ord(code[1].upper()) + 127397)
    except Exception:
        return ""

# build display labels with flags and map to competition id
comp_display_list = []
comp_map = {}
for comp in competitions:
    flag = country_code_to_emoji(comp.get("area_code"))
    area = comp.get("area") or ""
    name = comp.get("name") or ""
    display = f"{flag} {name} — {area}" if flag else f"{name} — {area}"
    comp_display_list.append(display)
    # map display label to full comp dict so we can try id or code later
    comp_map[display] = comp

comp_display_list = sorted(comp_display_list)

st.markdown("<div class='card'>", unsafe_allow_html=True)

competition_choice = st.selectbox("Compétition", comp_display_list)
competition_info = comp_map.get(competition_choice)
competition_id = None
competition_code = None
if competition_info:
    competition_id = competition_info.get("id")
    competition_code = competition_info.get("code")
    competition_flag = competition_info.get("area_flag")
else:
    competition_flag = None

# Charger dynamiquement la liste des équipes lorsque la compétition change
if "selected_competition" not in st.session_state or st.session_state.get("selected_competition") != competition_choice:
    st.session_state["selected_competition"] = competition_choice
    # afficher un loader pendant la récupération
    with st.spinner("Chargement des équipes..."):
        # try by id first, then by code
        teams = []
        if competition_id:
            teams = get_teams_for_competition(competition_id)
        if not teams and competition_code:
            teams = get_teams_for_competition(competition_code)
        st.session_state["teams"] = teams or []

teams = st.session_state.get("teams", [])
team_names = [t.get("name") for t in teams]
team_id_map = {t.get("name"): t.get("id") for t in teams}
team_crest_map = {t.get("name"): t.get("crestUrl") for t in teams}

if not team_names:
    st.info("Aucune équipe disponible pour cette compétition.")

st.markdown("<div class='inputs-row'>", unsafe_allow_html=True)
col1, col2 = st.columns(2)
with col1:
    st.markdown("<div class='input-col'>", unsafe_allow_html=True)
    if team_names:
        home_team = st.selectbox("Equipe Domicile", team_names)
    else:
        home_team = st.text_input("Equipe Domicile (ex: Barcelona)")
    # afficher logo
    try:
        logo = team_crest_map.get(home_team)
        if logo:
            st.image(logo, width=72)
    except Exception:
        pass
    st.markdown("</div>", unsafe_allow_html=True)

with col2:
    st.markdown("<div class='input-col'>", unsafe_allow_html=True)
    if team_names:
        away_team = st.selectbox("Equipe Extérieure", team_names)
    else:
        away_team = st.text_input("Equipe Extérieure (ex: Real Madrid)")
    try:
        logo = team_crest_map.get(away_team)
        if logo:
            st.image(logo, width=72)
    except Exception:
        pass
    st.markdown("</div>", unsafe_allow_html=True)

# afficher drapeau / image de la compétition sélectionnée
if competition_flag:
    try:
        if isinstance(competition_flag, str) and competition_flag.startswith("http"):
            st.image(competition_flag, width=48)
    except Exception:
        pass

st.markdown("</div>", unsafe_allow_html=True)
st.markdown("</div>", unsafe_allow_html=True)

# -----------------------------------
# BUTTON
# -----------------------------------

if st.button("Exécuter l'Analyse"):

    if home_team and away_team:

        with st.spinner("Analyse en cours..."):
            # si les équipes viennent du selectbox, utiliser les ids
            try:
                home_id = team_id_map.get(home_team)
            except Exception:
                home_id = None
            try:
                away_id = team_id_map.get(away_team)
            except Exception:
                away_id = None

            if home_id and away_id and competition_id:
                home_stats = get_team_stats_by_id(home_id, competition_id)
                away_stats = get_team_stats_by_id(away_id, competition_id)
            else:
                # fallback: try fuzzy search within competition
                home_stats = get_team_stats_fd(home_team, competition_id)
                away_stats = get_team_stats_fd(away_team, competition_id)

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

            st.success(f"Analyse : {display_home} vs {display_away}")

            st.subheader("🏆 Top 3 Scores Probables")
            for score, prob in results:
                st.write(f"⚽ {score} → {prob:.2f}%")

            # Detailed probability matrix and derived metrics
            probs, home_dist, away_dist = full_score_distribution(home_attack, away_attack, max_goals=6)
            oneXtwo = compute_1x2(probs)
            ou25 = compute_over_under(probs, threshold=2.5)
            btts_prob = compute_btts(probs)

            # Monte-Carlo simulation
            sim_results, sim_avg_home, sim_avg_away = simulate_match(home_attack, away_attack, sims=3000)

            # xG proxy (simple)
            xg_home = estimate_xg_proxy(home_attack, away_attack)
            xg_away = estimate_xg_proxy(away_attack, home_attack)

            # form
            home_form = get_team_form(home_id, competition_id) if home_id else None
            away_form = get_team_form(away_id, competition_id) if away_id else None

            # Final decisions
            top_score = results[0][0]
            exact_score = top_score
            prediction_1X2 = max(oneXtwo, key=oneXtwo.get)
            prediction_overunder = "Over 2.5" if ou25.get('over', 0) > ou25.get('under', 0) else "Under 2.5"
            prediction_btts = "Yes" if btts_prob > 50 else "No"

            # Output panel
            st.subheader("📌 Résumé & Décision Finale")
            st.write(f"**Score exact recommandé:** `{exact_score[0]}-{exact_score[1]}`")
            st.write(f"**Pronostic 1X2:** {prediction_1X2.upper()} ({oneXtwo[prediction_1X2]:.1f}%)")
            st.write(f"**Over/Under 2.5:** {prediction_overunder} (Over: {ou25.get('over'):.1f}%, Under: {ou25.get('under'):.1f}%)")
            st.write(f"**BTTS:** {prediction_btts} ({btts_prob:.1f}%)")
            st.write(f"**xG (est.) :** {xg_home:.2f} vs {xg_away:.2f} (proxy)")

            st.subheader("🔎 Probabilités détaillées")
            # Show top 8 from sim_results or probs
            sim_list = sorted(sim_results.items(), key=lambda x: x[1], reverse=True)[:8]
            st.write("Top scores (simulation %):")
            for (h, a), p in sim_list:
                st.write(f"{h}-{a}: {p:.2f}%")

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
            if competition_id and home_id and away_id:
                h2h = get_head_to_head(competition_id, home_id, away_id)
                if h2h and h2h.get('count', 0) > 0:
                    st.subheader("⚔️ Rencontres directes")
                    st.write(f"Nombre de rencontres: {h2h.get('count')}")
                    st.write(f"Score cumulé: {h2h.get('home_goals')} - {h2h.get('away_goals')}")
                    st.write(f"BTTS dans ces rencontres: {h2h.get('btts')}")
                    st.write(f"Résultats: {h2h.get('home_wins')} victoires domicile, {h2h.get('away_wins')} victoires extérieur, {h2h.get('draws')} nuls")

                    # --- Export PDF UI ---
                    st.markdown("---")
                    st.subheader("📥 Exporter la prédiction")

                    # Build summary and stats for PDF
                    summary_lines = []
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
                            pdf_bytes = generate_prediction_pdf(display_home, display_away, team_crest_map.get(home_team), team_crest_map.get(away_team), summary_lines, stats_left, stats_right, extra_notes)
                        except Exception:
                            pdf_bytes = None

                    if not PDF_LIB_AVAILABLE or pdf_bytes is None:
                        st.warning("L'export PDF n'a pas pu être généré. Un fichier texte contenant la synthèse sera proposé en remplacement.")

                    # Always display a nice export icon: prefer generated PNG, fallback to SVG data URI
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
                        # Always show an Export PDF control; if PDF not available, show instructive message and TXT fallback
                        # Prepare TXT fallback content
                        text_lines = []
                        text_lines.append(f"{display_home} vs {display_away} — Prédiction")
                        text_lines.append("")
                        text_lines.extend(summary_lines)
                        text_lines.append("")
                        text_lines.append("Stats Equipe Domicile:")
                        text_lines.extend(stats_left if stats_left else ["N/A"])
                        text_lines.append("")
                        text_lines.append("Stats Equipe Extérieure:")
                        text_lines.extend(stats_right if stats_right else ["N/A"])
                        text_lines.append("")
                        text_lines.extend(extra_notes)
                        text_content = "\n".join(text_lines)

                        if pdf_bytes:
                            st.download_button(label="📤 Exporter en PDF", data=pdf_bytes, file_name=f"{display_home}_vs_{display_away}_prediction.pdf", mime='application/pdf')
                            # also offer TXT if user wants
                            st.download_button(label="📥 Télécharger la synthèse (TXT)", data=text_content.encode('utf-8'), file_name=f"{display_home}_vs_{display_away}_prediction.txt", mime='text/plain')
                        else:
                            if st.button("📤 Exporter en PDF"):
                                st.info("L'export PDF n'est pas disponible ici. Installez 'reportlab' et 'Pillow' (pip install reportlab pillow) ou utilisez l'option TXT ci-dessous.")
                            st.download_button(label="📥 Télécharger la synthèse (TXT)", data=text_content.encode('utf-8'), file_name=f"{display_home}_vs_{display_away}_prediction.txt", mime='text/plain')

    else:
        st.error("Veuillez remplir les deux équipes")