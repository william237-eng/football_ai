# ============================================================================
# EXAMPLE: WORLDWIDE COMPETITIONS DASHBOARD
# Football AI - Complete Implementation Example
# ============================================================================

"""
This example shows how to use all the new worldwide competitions features
in your Football AI application.

This demonstrates:
1. Competition selection from 150+ worldwide competitions
2. Real-time API integration with SportMonks and Football-Data
3. Team selection with automatic roster loading
4. Live match display with real-time updates
5. Team statistics and H2H comparison
6. Professional responsive UI

To use this:
1. Replace the main section of app.py with this code
2. Make sure competitions.py and ui_components.py are in the same directory
3. Run: streamlit run app.py
"""

import streamlit as st
import sys
from datetime import datetime
from competitions import (
    ALL_COMPETITIONS,
    get_competition,
    get_competitions_by_region,
    get_competitions_by_country,
    get_competitions_by_type,
)
from ui_components import (
    render_competition_sidebar,
    render_competition_header,
    render_live_matches_section,
    render_team_selection,
    render_standings_section,
    render_team_stats,
    render_h2h_section,
    render_injury_report,
    render_prediction_card,
    inject_responsive_css,
)

# Import existing app functions (these are from your original app.py)
# Uncomment after integrating with your app.py
# from app import (
#     get_live_fixtures_sm,
#     get_fixtures_sm,
#     get_teams_for_competition,
#     get_team_stats_by_id,
#     get_h2h_sm,
#     get_team_form,
#     sportmonks_get,
#     api_log,
#     ACTIVE_PROVIDER,
# )


# ============================================================================
# PAGE CONFIGURATION
# ============================================================================

st.set_page_config(
    page_title="⚽ Football AI - Worldwide",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Inject CSS
inject_responsive_css()

# ============================================================================
# MAIN APPLICATION
# ============================================================================

def main():
    """Main application entry point."""
    
    # Initialize session state
    if "selected_competition" not in st.session_state:
        st.session_state.selected_competition = "Premier League"
    
    if "selected_team" not in st.session_state:
        st.session_state.selected_team = None
    
    if "auto_refresh" not in st.session_state:
        st.session_state.auto_refresh = False
    
    # ========================================================================
    # SIDEBAR: COMPETITION SELECTION
    # ========================================================================
    
    with st.sidebar:
        st.markdown("# ⚽ Football AI")
        st.markdown("*Worldwide Football Competition Coverage*")
        st.markdown("---")
        
        # Settings
        st.markdown("### ⚙️ Settings")
        auto_refresh = st.checkbox("🔄 Auto-refresh matches", value=st.session_state.auto_refresh)
        refresh_interval = st.slider("Refresh interval (seconds)", 15, 120, 30) if auto_refresh else 30
        st.session_state.auto_refresh = auto_refresh
        
        st.markdown("---")
        
        # Competition selection with enhanced sidebar
        selected_comp = render_competition_sidebar()
        st.session_state.selected_competition = selected_comp
        
        st.markdown("---")
        
        # Show competition info in sidebar
        comp_data = get_competition(selected_comp)
        if comp_data:
            st.markdown("### 📊 Competition Info")
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Type", comp_data.get("type", "N/A").title())
            with col2:
                st.metric("Region", comp_data.get("region", "N/A").replace("_", " ").title())
            
            if comp_data.get("country"):
                st.info(f"🏠 {comp_data.get('country')}")
            if comp_data.get("frequency"):
                st.caption(f"📅 {comp_data.get('frequency')}")
            if comp_data.get("tier"):
                st.caption(f"🏅 Tier {comp_data.get('tier')}")
        
        st.markdown("---")
        
        # Quick links to related competitions
        st.markdown("### 🔗 Related Competitions")
        comp_type = comp_data.get("type")
        comp_region = comp_data.get("region")
        
        if comp_type and comp_type != "special":
            same_type = get_competitions_by_type(comp_type)
            if same_type and len(same_type) > 1:
                related = list(same_type.keys())[:5]
                for related_comp in related:
                    if related_comp != selected_comp:
                        if st.button(f"• {related_comp}", key=f"btn_{related_comp}"):
                            st.session_state.selected_competition = related_comp
                            st.rerun()
    
    # ========================================================================
    # MAIN CONTENT AREA
    # ========================================================================
    
    # Header with app title
    st.markdown("""
    <div style="text-align: center; margin-bottom: 32px;">
        <div style="font-size: 42px; font-weight: 800; margin-bottom: 8px;">
            ⚽ Football AI
        </div>
        <div style="font-size: 16px; color: #64748b;">
            Analyse en temps réel • 150+ compétitions mondiales • Prédictions IA
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Competition header
    render_competition_header(st.session_state.selected_competition)
    
    # ========================================================================
    # LIVE MATCHES SECTION
    # ========================================================================
    
    st.markdown("### 🔴 LIVE MATCHES")
    
    # Placeholder for live matches
    # In production, replace with actual API calls
    live_matches_placeholder = st.container()
    with live_matches_placeholder:
        st.info("🔄 Fetching live matches from API...")
        # render_live_matches_section([])  # Pass real data from API
    
    # ========================================================================
    # TEAM SELECTION
    # ========================================================================
    
    st.markdown("### ⚽ SELECT TEAMS FOR ANALYSIS")
    
    col1, col_vs, col2 = st.columns([1, 0.2, 1], gap="large")
    
    with col1:
        st.markdown("#### Home Team")
        # Placeholder - in production fetch teams from API
        home_team = st.selectbox(
            "Select home team",
            ["Team 1", "Team 2", "Team 3"],
            label_visibility="collapsed",
            key="home_team"
        )
    
    with col_vs:
        st.markdown("#### VS")
        st.markdown("")  # Spacer
        st.markdown("")  # Spacer
        st.markdown("<div style='text-align: center; font-size: 20px; font-weight: 700;'>VS</div>", unsafe_allow_html=True)
    
    with col2:
        st.markdown("#### Away Team")
        # Placeholder - in production fetch teams from API
        away_team = st.selectbox(
            "Select away team",
            ["Team A", "Team B", "Team C"],
            label_visibility="collapsed",
            key="away_team"
        )
    
    # ========================================================================
    # STATISTICS SECTION
    # ========================================================================
    
    if home_team or away_team:
        st.markdown("---")
        st.markdown("### 📊 TEAM STATISTICS")
        
        col1, col2 = st.columns(2, gap="large")
        
        with col1:
            if home_team:
                st.markdown(f"#### {home_team}")
                # Placeholder stats - replace with real API data
                render_team_stats(home_team, {
                    "attack": 2.45,
                    "defense": 0.98,
                    "matches": 25,
                    "goals_for": 61,
                })
        
        with col2:
            if away_team:
                st.markdown(f"#### {away_team}")
                # Placeholder stats - replace with real API data
                render_team_stats(away_team, {
                    "attack": 2.12,
                    "defense": 1.15,
                    "matches": 25,
                    "goals_for": 53,
                })
        
        # ====================================================================
        # H2H SECTION
        # ====================================================================
        
        st.markdown("---")
        st.markdown("### 🎯 HEAD-TO-HEAD HISTORY")
        
        # Placeholder H2H data
        h2h_placeholder = st.container()
        with h2h_placeholder:
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Home Wins", 5, help="Times home team won")
            with col2:
                st.metric("Draws", 3, help="Times match ended in draw")
            with col3:
                st.metric("Away Wins", 4, help="Times away team won")
        
        # ====================================================================
        # PREDICTION SECTION
        # ====================================================================
        
        st.markdown("---")
        st.markdown("### 🤖 AI MATCH PREDICTION")
        
        # Placeholder prediction card
        render_prediction_card({
            "home_team": home_team or "Home Team",
            "away_team": away_team or "Away Team",
            "predicted_score": "2-1",
            "confidence": 78,
            "probs": {
                "home_win": 45.2,
                "draw": 28.5,
                "away_win": 26.3
            },
            "btts": 62.5,
            "over_2_5": 71.2,
        })
    
    # ========================================================================
    # STANDINGS SECTION
    # ========================================================================
    
    st.markdown("---")
    st.markdown("### 🏅 LEAGUE STANDINGS")
    
    standings_placeholder = st.container()
    with standings_placeholder:
        st.info("📊 Standings data will be fetched from the API")
        # render_standings_section({})  # Pass real data from API
    
    # ========================================================================
    # FOOTER
    # ========================================================================
    
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; padding: 24px; color: #64748b; font-size: 13px;">
        <div>⚽ Football AI v2.0 • Worldwide Coverage</div>
        <div style="margin-top: 8px;">Data from SportMonks & Football-Data APIs</div>
        <div style="margin-top: 8px;">🔄 Last update: {}</div>
    </div>
    """.format(datetime.now().strftime("%H:%M:%S")), unsafe_allow_html=True)


# ============================================================================
# HELPER FUNCTIONS FOR API INTEGRATION
# ============================================================================

def fetch_teams_for_competition(comp_name: str) -> list:
    """
    Fetch teams for a selected competition from API.
    
    Replace this with your actual API integration.
    """
    comp = get_competition(comp_name)
    api_id = comp.get("sportmonks_id") or comp.get("football_data_id")
    
    if not api_id:
        return []
    
    # This is where you'd call:
    # teams = get_teams_for_competition(api_id)
    # return teams
    
    return []


def fetch_live_matches(comp_name: str) -> list:
    """
    Fetch live matches for a competition from API.
    
    Replace this with your actual API integration.
    """
    # This is where you'd call:
    # live_matches = get_live_fixtures_sm(limit=50)
    # return [m for m in live_matches if m.get('competition') == comp_name]
    
    return []


def fetch_standings(comp_name: str) -> dict:
    """
    Fetch standings for a competition from API.
    
    Replace this with your actual API integration.
    """
    comp = get_competition(comp_name)
    api_id = comp.get("sportmonks_id")
    
    if not api_id:
        return {}
    
    # This is where you'd call:
    # standings = sportmonks_get(f"/standings/season/{api_id}")
    # return standings
    
    return {}


def fetch_team_stats(team_name: str, comp_name: str) -> dict:
    """
    Fetch team statistics for a team in a competition.
    
    Replace this with your actual API integration.
    """
    # This is where you'd call:
    # team_id = find_team_id(team_name, comp_name)
    # comp_id = get_competition(comp_name).get('football_data_id')
    # stats = get_team_stats_by_id(team_id, comp_id)
    # return stats
    
    return {}


# ============================================================================
# ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    main()
