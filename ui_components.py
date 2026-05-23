# ============================================================================
# ENHANCED UI MODULE FOR FOOTBALL AI
# Worldwide Competition Integration & Real-time Match Display
# ============================================================================

"""
Enhanced UI components for displaying worldwide football competitions,
live matches, standings, and team statistics with professional styling.
"""

import streamlit as st
from competitions import ALL_COMPETITIONS, get_competitions_by_region, get_competitions_by_country, get_competitions_by_type


# ============================================================================
# COMPETITION GROUPING & FILTERING
# ============================================================================

def get_competition_categories():
    """Return competitions organized by category for sidebar navigation."""
    return {
        "🌍 International": get_competitions_by_type("international"),
        "🏆 UEFA (Europe)": {k: v for k, v in ALL_COMPETITIONS.items() if v.get("region") == "europe" and v.get("type") in ["regional", "club"]},
        "🇬🇧 England": get_competitions_by_country("England"),
        "🇪🇸 Spain": get_competitions_by_country("Spain"),
        "🇩🇪 Germany": get_competitions_by_country("Germany"),
        "🇮🇹 Italy": get_competitions_by_country("Italy"),
        "🇫🇷 France": get_competitions_by_country("France"),
        "🇵🇹 Portugal": get_competitions_by_country("Portugal"),
        "🇳🇱 Netherlands": get_competitions_by_country("Netherlands"),
        "🇧🇪 Belgium": get_competitions_by_country("Belgium"),
        "🇹🇷 Turkey": get_competitions_by_country("Turkey"),
        "🇸🇦 Saudi Arabia": get_competitions_by_country("Saudi Arabia"),
        "🇺🇸 North America": get_competitions_by_region("north_america"),
        "🌎 South America": get_competitions_by_region("south_america"),
        "🌍 Africa": get_competitions_by_region("africa"),
        "🌏 Asia": get_competitions_by_region("asia"),
        "🇯🇵 Japan": get_competitions_by_country("Japan"),
        "🇰🇷 South Korea": get_competitions_by_country("South Korea"),
        "🇨🇳 China": get_competitions_by_country("China"),
        "🇦🇺 Australia": get_competitions_by_country("Australia"),
    }


def get_all_competition_names():
    """Get flat list of all competition names for selection."""
    return sorted(list(ALL_COMPETITIONS.keys()))


def get_competition_flag(competition_name: str) -> str:
    """Get flag emoji for a competition based on country/region."""
    comp = ALL_COMPETITIONS.get(competition_name, {})
    country = comp.get("country")
    region = comp.get("region")
    
    # Country flags
    country_flags = {
        "England": "🇬🇧",
        "Spain": "🇪🇸",
        "Germany": "🇩🇪",
        "Italy": "🇮🇹",
        "France": "🇫🇷",
        "Portugal": "🇵🇹",
        "Netherlands": "🇳🇱",
        "Belgium": "🇧🇪",
        "Turkey": "🇹🇷",
        "Saudi Arabia": "🇸🇦",
        "Brazil": "🇧🇷",
        "Argentina": "🇦🇷",
        "Chile": "🇨🇱",
        "Colombia": "🇨🇴",
        "Japan": "🇯🇵",
        "South Korea": "🇰🇷",
        "China": "🇨🇳",
        "Australia": "🇦🇺",
        "USA": "🇺🇸",
        "Canada": "🇨🇦",
    }
    
    if country:
        return country_flags.get(country, "⚽")
    
    # Regional flags
    region_flags = {
        "europe": "🇪🇺",
        "south_america": "🌎",
        "africa": "🌍",
        "asia": "🌏",
        "north_america": "🇺🇸",
        "world": "🌐",
    }
    
    return region_flags.get(region, "⚽")


def render_competition_sidebar():
    """Render sidebar with competition categories and selection."""
    st.sidebar.markdown("### 🏆 COMPÉTITIONS MONDIALES")
    
    # Add search/filter options
    col1, col2 = st.sidebar.columns(2)
    with col1:
        search_query = st.sidebar.text_input("🔍 Chercher", placeholder="Ligue 1, Premier...")
    with col2:
        filter_type = st.sidebar.selectbox(
            "Catégorie",
            ["Toutes", "Domestique", "Coupes", "International", "Régionales"],
            label_visibility="collapsed"
        )
    
    # Filter competitions based on search and type
    competitions = get_all_competition_names()
    
    if search_query:
        competitions = [c for c in competitions if search_query.lower() in c.lower()]
    
    if filter_type == "Domestique":
        competitions = [c for c in competitions if ALL_COMPETITIONS.get(c, {}).get("type") == "domestic"]
    elif filter_type == "Coupes":
        competitions = [c for c in competitions if "cup" in ALL_COMPETITIONS.get(c, {}).get("type", "").lower()]
    elif filter_type == "International":
        competitions = [c for c in competitions if ALL_COMPETITIONS.get(c, {}).get("type") == "international"]
    elif filter_type == "Régionales":
        competitions = [c for c in competitions if ALL_COMPETITIONS.get(c, {}).get("type") == "regional"]
    
    # Display competition list with flags
    st.sidebar.markdown("---")
    selected_comp = st.sidebar.radio(
        "Sélectionner une compétition",
        options=competitions,
        format_func=lambda x: f"{get_competition_flag(x)} {x}",
        label_visibility="collapsed",
    )
    
    return selected_comp


def render_competition_header(competition_name: str):
    """Render header section for selected competition."""
    comp = ALL_COMPETITIONS.get(competition_name, {})
    flag = get_competition_flag(competition_name)
    country = comp.get("country")
    region = comp.get("region")
    comp_type = comp.get("type")
    
    # Build header with competition info
    st.markdown(f"""
    <div class="glass-card" style="margin-bottom: 24px; padding: 20px;">
        <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 16px;">
            <div>
                <div style="font-size: 32px; margin-bottom: 8px;">{flag} {competition_name}</div>
                <div style="font-size: 14px; color: #64748b;">
                    {'🏠 ' + country if country else '🌍 ' + region if region else ''}
                    {' • ' + comp_type if comp_type else ''}
                </div>
            </div>
            <div style="text-align: right;">
                <div style="font-size: 12px; color: #64748b; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 8px;">
                    Statut
                </div>
                <div style="padding: 8px 16px; background: rgba(34, 197, 94, 0.12); border-radius: 999px; color: #15803d; font-weight: 700; font-size: 13px;">
                    ✓ ACTIF
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_live_matches_section(matches_data: list):
    """Render live matches section with real-time updates."""
    if not matches_data:
        st.info("Aucun match en direct actuellement pour cette compétition.")
        return
    
    st.markdown("### 🔴 MATCHS EN DIRECT")
    
    for match in matches_data[:10]:
        try:
            home_team = match.get("home_team_name") or match.get("home_name") or "Équipe A"
            away_team = match.get("away_team_name") or match.get("away_name") or "Équipe B"
            home_score = match.get("home_score") or match.get("score_home") or 0
            away_score = match.get("away_score") or match.get("score_away") or 0
            minute = match.get("minute") or match.get("time", {}).get("minute") or "-"
            status = match.get("status") or "LIVE"
            
            st.markdown(f"""
            <div class="match-card" style="border-left: 4px solid #ef4444; margin-bottom: 12px;">
                <div style="display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap;">
                    <div style="flex: 1; min-width: 200px;">
                        <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                            <strong>{home_team}</strong>
                            <strong>{away_team}</strong>
                        </div>
                        <div style="font-size: 12px; color: #64748b;">
                            🔴 LIVE • {minute}' | {status}
                        </div>
                    </div>
                    <div style="text-align: center; padding: 8px 16px; background: rgba(0,0,0,0.05); border-radius: 8px;">
                        <div style="font-size: 24px; font-weight: 800;">
                            {home_score}-{away_score}
                        </div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        except Exception as e:
            continue


def render_team_selection(competition_name: str, teams: list):
    """Render team selection section."""
    if not teams:
        st.warning("Aucune équipe disponible pour cette compétition.")
        return None
    
    st.markdown("### ⚽ SÉLECTIONNER UNE ÉQUIPE")
    
    team_names = [t.get("name") for t in teams if t.get("name")]
    if not team_names:
        return None
    
    selected_team = st.selectbox(
        "Équipe",
        options=team_names,
        label_visibility="collapsed"
    )
    
    return selected_team


def render_standings_section(standings_data: dict):
    """Render league standings table."""
    if not standings_data:
        st.info("Données de classement non disponibles.")
        return
    
    st.markdown("### 🏅 CLASSEMENT")
    
    # Convert standings to display format
    rows = standings_data.get("standings", [])
    if rows:
        st.dataframe(
            rows,
            use_container_width=True,
            hide_index=True,
            column_config={
                "position": st.column_config.NumberColumn("Pos", width=50),
                "team_name": st.column_config.TextColumn("Équipe", width=250),
                "played": st.column_config.NumberColumn("MJ", width=50),
                "won": st.column_config.NumberColumn("V", width=50),
                "drawn": st.column_config.NumberColumn("N", width=50),
                "lost": st.column_config.NumberColumn("D", width=50),
                "points": st.column_config.NumberColumn("Pts", width=50),
                "goal_difference": st.column_config.NumberColumn("DF", width=50),
            },
        )


def render_team_stats(team_name: str, stats: dict):
    """Render team statistics section."""
    st.markdown(f"### 📊 STATISTIQUES: {team_name}")
    
    if not stats:
        st.info("Statistiques non disponibles.")
        return
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Attaque", f"{stats.get('attack', 0):.2f}")
    with col2:
        st.metric("Défense", f"{stats.get('defense', 0):.2f}")
    with col3:
        st.metric("Matchs joués", stats.get('matches', 0))
    with col4:
        st.metric("Buts pour", stats.get('goals_for', 0))


def render_h2h_section(h2h_data: list, team_a: str, team_b: str):
    """Render head-to-head comparison."""
    st.markdown(f"### 🎯 H2H: {team_a} vs {team_b}")
    
    if not h2h_data:
        st.info("Aucune confrontation antérieure disponible.")
        return
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Victoires A", sum(1 for m in h2h_data if m.get("winner") == "home"))
    with col2:
        st.metric("Matchs nuls", sum(1 for m in h2h_data if m.get("winner") == "draw"))
    with col3:
        st.metric("Victoires B", sum(1 for m in h2h_data if m.get("winner") == "away"))


def render_injury_report(injuries: list, team_name: str):
    """Render injury/absence report."""
    st.markdown(f"### 🩹 BLESSURES: {team_name}")
    
    if not injuries:
        st.success("Aucune blessure signalée.")
        return
    
    for injury in injuries[:10]:
        st.markdown(f"""
        <div style="padding: 12px; background: rgba(239, 68, 68, 0.08); border-left: 3px solid #ef4444; border-radius: 6px; margin-bottom: 8px;">
            <div style="font-weight: 700; color: #0f172a;">{injury.get('player', 'Joueur inconnu')}</div>
            <div style="font-size: 13px; color: #64748b; margin-top: 4px;">
                {injury.get('status', 'Blessure')} • Retour estimé: {injury.get('return_date', 'TBD')}
            </div>
        </div>
        """, unsafe_allow_html=True)


def render_prediction_card(prediction: dict):
    """Render match prediction card."""
    st.markdown(f"""
    <div class="prediction-card" style="margin-bottom: 16px;">
        <div style="display: flex; justify-content: space-between; align-items: start; gap: 16px; flex-wrap: wrap;">
            <div>
                <div style="font-weight: 700; font-size: 16px; margin-bottom: 8px;">
                    {prediction.get('home_team')} vs {prediction.get('away_team')}
                </div>
                <div style="font-size: 13px; color: #64748b;">
                    Score prédit: <strong>{prediction.get('predicted_score', 'N/A')}</strong>
                </div>
            </div>
            <div style="text-align: right;">
                <div style="font-size: 24px; font-weight: 800; color: #2563eb;">
                    {prediction.get('confidence', 50)}%
                </div>
                <div style="font-size: 12px; color: #64748b; margin-top: 4px;">
                    Confiance IA
                </div>
            </div>
        </div>
        
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(100px, 1fr)); gap: 12px; margin-top: 16px;">
            <div style="background: rgba(59, 130, 246, 0.06); padding: 12px; border-radius: 8px;">
                <div style="font-size: 12px; color: #64748b; text-transform: uppercase; margin-bottom: 4px;">1X2</div>
                <div style="font-size: 14px; font-weight: 700;">
                    {prediction.get('probs', {}).get('home_win', 0):.1f}% | {prediction.get('probs', {}).get('draw', 0):.1f}% | {prediction.get('probs', {}).get('away_win', 0):.1f}%
                </div>
            </div>
            <div style="background: rgba(34, 197, 94, 0.06); padding: 12px; border-radius: 8px;">
                <div style="font-size: 12px; color: #64748b; text-transform: uppercase; margin-bottom: 4px;">BTTS</div>
                <div style="font-size: 14px; font-weight: 700;">
                    {prediction.get('btts', 0):.1f}%
                </div>
            </div>
            <div style="background: rgba(251, 146, 60, 0.06); padding: 12px; border-radius: 8px;">
                <div style="font-size: 12px; color: #64748b; text-transform: uppercase; margin-bottom: 4px;">O/U 2.5</div>
                <div style="font-size: 14px; font-weight: 700;">
                    {prediction.get('over_2_5', 0):.1f}%
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ============================================================================
# RESPONSIVE DESIGN CSS
# ============================================================================

def inject_responsive_css():
    """Inject enhanced CSS for responsive and professional styling."""
    st.markdown("""
    <style>
    /* Global responsive */
    @media (max-width: 768px) {
        .glass-card {
            padding: 12px !important;
            margin: 8px 0 !important;
        }
        .stat-grid {
            grid-template-columns: repeat(2, 1fr) !important;
        }
        .match-card {
            flex-direction: column !important;
        }
    }
    
    @media (max-width: 480px) {
        .competition-selector {
            flex-direction: column !important;
        }
        h3 {
            font-size: 16px !important;
        }
        .stat-item {
            min-height: 80px !important;
        }
    }
    
    /* Smooth animations */
    .match-card {
        transition: all 0.3s cubic-bezier(0.2, 0.9, 0.2, 1);
    }
    .match-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 12px 24px rgba(37, 99, 235, 0.12) !important;
    }
    
    /* Dark mode support */
    @media (prefers-color-scheme: dark) {
        .glass-card {
            background: rgba(15, 23, 42, 0.5) !important;
            border-color: rgba(255, 255, 255, 0.1) !important;
        }
    }
    </style>
    """, unsafe_allow_html=True)
