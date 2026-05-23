# ============================================================================
# FOOTBALL AI - WORLDWIDE COMPETITIONS INTEGRATION GUIDE
# ============================================================================

## 📋 OVERVIEW

Your Football AI application now includes complete worldwide football competition coverage with:
- **150+ competitions** organized by region and country
- **Real-time API integration** with SportMonks and Football-Data.org
- **Professional responsive UI** with competition browser and team selector
- **Advanced statistics** including live scores, standings, H2H, injuries, and predictions

---

## 🚀 QUICK START

### 1. Install Dependencies (if needed)
```bash
pip install streamlit requests scipy reportlab pillow
```

### 2. Configuration
Set your API keys in `config.py` or `local_keys.py`:

```python
# config.py
SPORTMONKS_API_KEY = "your_sportmonks_key_here"
SPORTMONKS_BASE_URL = "https://api.sportmonks.com/v3/football"
```

Or use environment variables:
```bash
export SPORTMONKS_API_KEY="your_key"
export FOOTBALL_DATA_API_KEY="your_key"
```

### 3. Run the Application
```bash
streamlit run app.py
```

---

## 📁 FILE STRUCTURE

```
football_ai/
├── app.py                    # Main Streamlit application
├── config.py                 # API configuration (has your keys)
├── competitions.py           # NEW: Worldwide competitions database (150+ competitions)
├── ui_components.py          # NEW: Enhanced UI components for worldwide coverage
├── local_keys.py             # Optional: Local key overrides (for deployment)
├── requirements.txt          # Dependencies
├── README.md
└── .cache/                   # Caching directory for offline mode
```

---

## 🌍 COMPETITIONS DATABASE

### Features of `competitions.py`

The new `competitions.py` file provides:

#### **All Competitions Grouped by Region:**

```python
from competitions import ALL_COMPETITIONS, get_competitions_by_region

# Get all competitions
all_comps = ALL_COMPETITIONS

# Get competitions by region
europe_comps = get_competitions_by_region('europe')
south_america = get_competitions_by_region('south_america')
asia_comps = get_competitions_by_region('asia')
```

#### **Query Functions Available:**

```python
from competitions import (
    get_competition,                    # Get single competition details
    get_competitions_by_region,         # Get all comps in a region
    get_competitions_by_country,        # Get all comps in a country
    get_competitions_by_type,           # Get comps by type (domestic, international, etc.)
    get_league_names,                   # Get all competition names
    get_domestic_competitions,          # Get all domestic leagues
    get_international_competitions,     # Get all international competitions
    get_regional_competitions,          # Get all regional competitions (UEFA, CONMEBOL, etc.)
    get_cup_competitions,               # Get all cup competitions
)

# Examples
france_comps = get_competitions_by_country("France")
international = get_international_competitions()
cups = get_cup_competitions()
```

#### **Competition Metadata:**

Each competition has:
- `sportmonks_id` - SportMonks API ID (if available)
- `football_data_id` - Football-Data API ID (if available)
- `type` - Type of competition (domestic, international, regional, etc.)
- `region` - Geographic region
- `country` - Country (for domestic competitions)
- `tier` - League tier (for domestic leagues)
- `frequency` - How often held (annual, every 4 years, etc.)
- `logo_url` - Competition logo URL
- `gender` - Gender specification (women, mixed, etc.)
- `age_group` - Age group for youth competitions (U17, U20, U21, etc.)

---

## 🎨 UI COMPONENTS

### Features of `ui_components.py`

#### **1. Competition Sidebar Navigation**

```python
from ui_components import render_competition_sidebar

selected_competition = render_competition_sidebar()
# Returns: "Premier League", "La Liga", "UEFA Champions League", etc.
```

Features:
- Search/filter competitions
- Filter by type (Domestic, Cups, International, Regional)
- All competitions grouped by category
- Flag emojis for quick identification

#### **2. Competition Header**

```python
from ui_components import render_competition_header

render_competition_header("Premier League")
```

Shows:
- Competition name with flag
- Country/Region
- Competition type
- Active status badge

#### **3. Live Matches Display**

```python
from ui_components import render_live_matches_section

matches_data = [...]  # From API
render_live_matches_section(matches_data)
```

Features:
- Real-time score updates
- Live minute indicator
- Status badge (LIVE, HT, FT)
- Responsive card layout

#### **4. Team Selection**

```python
from ui_components import render_team_selection

selected_team = render_team_selection("Premier League", teams)
```

Returns selected team name for further analysis.

#### **5. Standings Display**

```python
from ui_components import render_standings_section

standings = {
    "standings": [
        {"position": 1, "team_name": "Manchester City", "played": 10, ...},
        ...
    ]
}
render_standings_section(standings)
```

#### **6. Team Statistics**

```python
from ui_components import render_team_stats

stats = {"attack": 2.45, "defense": 0.98, "matches": 10, "goals_for": 25}
render_team_stats("Manchester City", stats)
```

#### **7. Head-to-Head (H2H)**

```python
from ui_components import render_h2h_section

h2h_data = [...]  # Previous matches between teams
render_h2h_section(h2h_data, "Team A", "Team B")
```

#### **8. Injury Reports**

```python
from ui_components import render_injury_report

injuries = [
    {"player": "Harry Kane", "status": "Out", "return_date": "2024-02-15"},
    ...
]
render_injury_report(injuries, "Tottenham Hotspur")
```

#### **9. Prediction Card**

```python
from ui_components import render_prediction_card

prediction = {
    "home_team": "Liverpool",
    "away_team": "Manchester City",
    "predicted_score": "2-1",
    "confidence": 78,
    "probs": {"home_win": 45.2, "draw": 28.5, "away_win": 26.3},
    "btts": 62.5,
    "over_2_5": 71.2,
}
render_prediction_card(prediction)
```

---

## 🔌 API INTEGRATION

### **SportMonks Integration**

Used for real-time data. Primary endpoints:

```python
# In app.py - existing functions work with competitions
from app import sportmonks_get, get_fixtures_sm, get_live_fixtures_sm

# Get matches for a competition
fixtures = get_fixtures_sm(date_from="2024-01-15", date_to="2024-01-20")

# Get live matches
live = get_live_fixtures_sm(limit=50)

# Get standings
standings = sportmonks_get("/standings/season/2021")

# Get team form
form = get_team_form_sm(team_id=1, limit=5)

# Get H2H
h2h = get_h2h_sm(team_a=1, team_b=2)
```

### **Football-Data.org Integration**

Fallback provider with comprehensive data:

```python
from app import get_teams_for_competition, get_team_stats_by_id, get_team_form

# Get teams in a competition
teams = get_teams_for_competition(comp_id=39)  # Premier League

# Get team statistics
stats = get_team_stats_by_id(team_id=64, comp_id=39)  # Liverpool in PL

# Get team form (last 5 matches)
form = get_team_form(team_id=64, comp_id=39)
```

### **Example: Build a Competition Dashboard**

```python
import streamlit as st
from competitions import ALL_COMPETITIONS
from ui_components import (
    render_competition_sidebar,
    render_competition_header,
    render_live_matches_section,
    render_team_selection,
    render_standings_section,
)
from app import get_live_fixtures_sm, get_teams_for_competition, get_competitions_sm

# 1. Sidebar navigation
selected_comp_name = render_competition_sidebar()

# 2. Get API ID for competition
comp_data = ALL_COMPETITIONS.get(selected_comp_name, {})
api_id = comp_data.get("sportmonks_id") or comp_data.get("football_data_id")

# 3. Render header
render_competition_header(selected_comp_name)

# 4. Get and display live matches
live_matches = get_live_fixtures_sm(limit=20)
render_live_matches_section(live_matches)

# 5. Get and display teams
teams = get_teams_for_competition(api_id)
selected_team = render_team_selection(selected_comp_name, teams)

# 6. Display standings
standings = fetch_standings(api_id)  # Your function
render_standings_section(standings)
```

---

## 📊 DATA AVAILABLE FOR EACH MATCH

### Real-Time Match Data

```python
{
    "id": 12345,
    "home_team_name": "Liverpool",
    "away_team_name": "Manchester City",
    "home_score": 2,
    "away_score": 1,
    "minute": 78,
    "status": "LIVE",
    "competition": "Premier League",
    "possession": {"home": 55, "away": 45},
    "shots": {"home": 8, "away": 6},
    "shots_on_target": {"home": 5, "away": 4},
    "corners": {"home": 4, "away": 2},
    "fouls": {"home": 12, "away": 10},
    "yellow_cards": {"home": 1, "away": 2},
    "red_cards": {"home": 0, "away": 0},
    "xG": {"home": 2.1, "away": 1.8},
    "pass_accuracy": {"home": 87.5, "away": 84.2},
    "lineups": {
        "home": {"formation": "4-3-3", "players": [...]},
        "away": {"formation": "4-2-3-1", "players": [...]}
    },
    "recent_form": {
        "home": "WDWWW",
        "away": "DWWDL"
    },
    "injuries": [
        {"team": "home", "player": "Harry Kane", "return_date": "2024-02-15"}
    ]
}
```

### Team Statistics

```python
{
    "attack": 2.45,                    # Goals per game
    "defense": 0.98,                   # Goals conceded per game
    "matches": 25,                     # Matches played
    "goals_for": 61,                   # Total goals scored
    "goals_against": 25,               # Total goals conceded
    "btts_rate": 68.0,                 # Both teams to score percentage
    "clean_sheets": 8,
    "form": "WDWWW",                  # Last 5 matches
    "home_record": {"w": 5, "d": 1, "l": 2},
    "away_record": {"w": 4, "d": 2, "l": 3},
}
```

---

## 🎯 COMMON USE CASES

### 1. Monitor Live Matches Across All Competitions

```python
from ui_components import render_live_matches_section
from app import get_live_fixtures_sm

# Get all live matches
live_matches = get_live_fixtures_sm(limit=50)

# Display
render_live_matches_section(live_matches)
```

### 2. Browse Competitions by Region

```python
from competitions import get_competitions_by_region

europe_comps = get_competitions_by_region("europe")
for comp_name, comp_data in europe_comps.items():
    print(f"{comp_name}: {comp_data.get('type')}")
```

### 3. Get All Domestic Leagues

```python
from competitions import get_domestic_competitions

domestic = get_domestic_competitions()
# Returns: {"Premier League": {...}, "La Liga": {...}, ...}
```

### 4. Track International Qualifiers

```python
from competitions import get_competitions_by_type

qualifiers = get_competitions_by_type("international_qualifier")
# Returns: {"World Cup Qualifiers - UEFA": {...}, ...}
```

### 5. Compare Teams in H2H

```python
from app import get_h2h_sm
from ui_components import render_h2h_section

h2h = get_h2h_sm(team_a=1, team_b=2)
render_h2h_section(h2h, "Team A", "Team B")
```

---

## 🔧 CONFIGURATION REFERENCE

### Environment Variables

```bash
# API Keys
SPORTMONKS_API_KEY=your_key
FOOTBALL_DATA_API_KEY=your_key
API_FOOTBALL_KEY=your_key

# API Bases
SPORTMONKS_BASE=https://api.sportmonks.com/v3/football
FOOTBALL_DATA_BASE=https://api.football-data.org/v4
API_FOOTBALL_BASE=https://api-football-v1.p.rapidapi.com/v3

# Timeouts
FOOTBALL_REQUEST_TIMEOUT=20
REFRESH_INTERVAL=30
```

### Cache Directory

```python
# Automatically created at: .cache/
# Stores:
# - competitions.json (cached competition list)
# - teams_{comp_id}.json (cached team lists)
# - demo_matches.json (fallback demo data)
```

---

## 🐛 TROUBLESHOOTING

### Issue: "No competitions loaded"
**Solution:**
1. Check API key in `config.py` or environment
2. Verify internet connection
3. Check API status at `https://api.sportmonks.com`
4. Review API logs in Streamlit sidebar

### Issue: "No teams available for competition"
**Solution:**
1. Make sure competition ID mapping is correct
2. Some competitions may not have team data in the API
3. Use alternative API (Football-Data) if SportMonks fails

### Issue: Live matches not updating
**Solution:**
1. Enable auto-refresh in sidebar
2. Check cache with `st.cache_clear()`
3. Verify API rate limits haven't been exceeded

### Issue: Images (logos/flags) not loading
**Solution:**
1. Check image URLs are HTTPS
2. Verify no VPN/proxy is blocking image CDNs
3. Use placeholder if image fails

---

## 📈 PERFORMANCE OPTIMIZATION

### Caching Strategy

```python
# Competitions are cached for 24 hours
@st.cache_data(ttl=86400)
def get_competitions():
    return get_competitions_sm() or get_competitions_fd()

# Live matches cached for 30 seconds
@st.cache_data(ttl=30)
def get_live_matches():
    return get_live_fixtures_sm()

# Teams cached per competition
@st.cache_data(ttl=3600)
def get_teams(comp_id):
    return get_teams_for_competition(comp_id)
```

### API Rate Limiting

SportMonks: 100 requests/hour (Pro)
Football-Data: 10 requests/minute (free)

The app includes automatic retry logic with exponential backoff.

---

## 🌐 SUPPORTED COMPETITIONS

### Total: 150+ Competitions

**By Region:**
- 🇪🇺 Europe: 50+ (UEFA leagues, cups, Champions League, etc.)
- 🌎 South America: 20+ (CONMEBOL)
- 🌍 Africa: 15+ (CAF)
- 🌏 Asia: 18+ (AFC)
- 🇺🇸 North America: 8+ (MLS, CONCACAF)
- 🌐 International: 30+ (World Cup, Continental Championships, Qualifiers)
- 👶 Youth: 15+ (U17, U20, U21, Olympics)
- 👩 Women: 10+ (Women's leagues and tournaments)

---

## 📚 API DOCUMENTATION LINKS

- **SportMonks:** https://docs.sportmonks.com/football/
- **Football-Data:** https://www.football-data.org/documentation/api
- **API-Football:** https://rapidapi.com/api-sports/api/api-football/

---

## ✨ NEXT FEATURES

Planned enhancements:
- [ ] Advanced filtering by competition tier
- [ ] Custom team comparison tool
- [ ] Match notification system
- [ ] Betting odds integration
- [ ] Player transfer tracking
- [ ] Season statistics dashboard
- [ ] Mobile app companion
- [ ] Real-time momentum graphing

---

## 📞 SUPPORT

For issues or questions:
1. Check `.cache/` directory for API logs
2. Review `config.py` and API key configuration
3. Check internet connectivity
4. Verify API status and rate limits
5. Clear Streamlit cache: `streamlit cache clear`

---

## 📄 LICENSE

This Football AI application integrates with multiple APIs. Ensure you comply with:
- SportMonks Terms of Service
- Football-Data.org Terms of Service
- API-Football Terms of Service

Data is provided for informational purposes. Always verify accuracy for betting/professional use.

---

**Last Updated:** January 2024
**Version:** 2.0 (Worldwide Coverage)
**Status:** Production Ready ✓
