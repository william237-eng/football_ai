# ============================================================================
# LIVE PREDICTIONS UI
# Interface utilisateur pour afficher les matchs live avec prédictions
# ============================================================================

"""
Composants Streamlit pour afficher les matchs en direct enrichis
avec prédictions IA en temps réel.
"""

import streamlit as st
from datetime import datetime
from live_predictions import get_engine


def render_live_match_card(match: dict, show_stats: bool = True):
    """
    Affiche une carte de match en direct avec prédictions.
    
    Args:
        match: Données du match enrichi
        show_stats: Afficher les statistiques détaillées
    """
    try:
        # Extraire les données
        home_team = match.get('home_team', 'Équipe A')
        away_team = match.get('away_team', 'Équipe B')
        home_score = match.get('current_score', {}).get('home', 0)
        away_score = match.get('current_score', {}).get('away', 0)
        minute = str(match.get('minute', '-'))
        status = match.get('status', 'NS')
        competition = match.get('competition', 'Compétition')
        
        # Déterminer le badge de statut
        if status.upper() in ['LIVE', 'IN_PLAY', 'INPLAY']:
            status_badge = f"🔴 LIVE • {minute}'"
            status_color = "#ef4444"
        elif status.upper() in ['HT', 'HALFTIME']:
            status_badge = "⏸️ HT"
            status_color = "#f59e0b"
        elif status.upper() in ['FT', 'FINISHED']:
            status_badge = "✅ FT"
            status_color = "#22c55e"
        else:
            status_badge = "⏱️ NS"
            status_color = "#94a3b8"
        
        # Récupérer la prédiction
        prediction = match.get('prediction', {})
        has_pred = prediction.get('has_prediction', False)
        
        # ====================================================================
        # HEADER MATCH
        # ====================================================================
        
        st.markdown(f"""
        <div style="
            background: linear-gradient(135deg, rgba(15,23,42,0.8), rgba(30,41,59,0.8));
            border-left: 4px solid {status_color};
            border-radius: 12px;
            padding: 16px;
            margin-bottom: 12px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        ">
            <!-- Top row: Status & Competition -->
            <div style="
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 12px;
                flex-wrap: wrap;
                gap: 8px;
            ">
                <div style="
                    background: rgba({status_color}, 0.15);
                    padding: 6px 12px;
                    border-radius: 999px;
                    font-weight: 700;
                    font-size: 12px;
                    color: {status_color};
                ">
                    {status_badge}
                </div>
                <div style="
                    font-size: 12px;
                    color: #94a3b8;
                    font-weight: 600;
                    text-transform: uppercase;
                    letter-spacing: 0.08em;
                ">
                    🏆 {competition}
                </div>
            </div>
            
            <!-- Match row -->
            <div style="
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 16px;
                margin-bottom: 16px;
                flex-wrap: wrap;
            ">
                <!-- Home Team -->
                <div style="flex: 1; min-width: 120px;">
                    <div style="
                        font-size: 16px;
                        font-weight: 800;
                        color: #f1f5f9;
                        margin-bottom: 4px;
                        word-break: break-word;
                    ">
                        {home_team}
                    </div>
                </div>
                
                <!-- Score -->
                <div style="
                    background: rgba(15,23,42,0.5);
                    padding: 12px 24px;
                    border-radius: 8px;
                    text-align: center;
                    border: 1px solid rgba(255,255,255,0.1);
                ">
                    <div style="
                        font-size: 32px;
                        font-weight: 900;
                        color: #0ea5a4;
                        line-height: 1;
                    ">
                        {home_score}-{away_score}
                    </div>
                </div>
                
                <!-- Away Team -->
                <div style="flex: 1; min-width: 120px; text-align: right;">
                    <div style="
                        font-size: 16px;
                        font-weight: 800;
                        color: #f1f5f9;
                        margin-bottom: 4px;
                        word-break: break-word;
                    ">
                        {away_team}
                    </div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # ====================================================================
        # PRÉDICTIONS
        # ====================================================================
        
        if has_pred:
            pred_display = prediction.get('prediction', {}) if isinstance(prediction, dict) else {}
            
            # Récupérer les valeurs
            confidence = pred_display.get('confidence', 50)
            favorite = pred_display.get('favorite_label', 'N/A')
            probs = pred_display.get('probabilities', {})
            btts = pred_display.get('btts', 0)
            over_2_5 = pred_display.get('over_2_5', 0)
            predicted_score = pred_display.get('predicted_score', '1-1')
            recommendation = pred_display.get('recommendation', 'MEDIUM')
            conf_color = pred_display.get('confidence_color', '#64748b')
            
            # ===== PRÉDICTIONS VISUELLES =====
            st.markdown(f"""
            <div style="
                background: linear-gradient(135deg, rgba(59,130,246,0.1), rgba(14,165,211,0.1));
                border: 1px solid rgba(59,130,246,0.2);
                border-radius: 12px;
                padding: 14px;
                margin-bottom: 12px;
            ">
                <!-- Header prédictions -->
                <div style="
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    margin-bottom: 12px;
                    flex-wrap: wrap;
                    gap: 8px;
                ">
                    <div style="
                        font-weight: 700;
                        color: #0f172a;
                        font-size: 14px;
                        text-transform: uppercase;
                        letter-spacing: 0.08em;
                    ">
                        🤖 PRÉDICTIONS IA
                    </div>
                    <div style="
                        background: {conf_color};
                        color: white;
                        padding: 4px 12px;
                        border-radius: 999px;
                        font-weight: 700;
                        font-size: 12px;
                    ">
                        {confidence:.0f}% Confiance
                    </div>
                </div>
                
                <!-- Favori -->
                <div style="
                    background: rgba(15,23,42,0.3);
                    padding: 10px;
                    border-radius: 8px;
                    margin-bottom: 10px;
                    border-left: 3px solid {conf_color};
                ">
                    <div style="font-size: 12px; color: #94a3b8; text-transform: uppercase; margin-bottom: 4px;">
                        Favori
                    </div>
                    <div style="font-weight: 700; color: #0f172a; font-size: 16px;">
                        ⭐ {favorite}
                    </div>
                </div>
                
                <!-- Grille de prédictions -->
                <div style="
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(80px, 1fr));
                    gap: 8px;
                ">
                    <!-- 1X2 -->
                    <div style="
                        background: rgba(59,130,246,0.12);
                        padding: 10px;
                        border-radius: 8px;
                        text-align: center;
                    ">
                        <div style="font-size: 11px; color: #475569; font-weight: 600; margin-bottom: 4px;">
                            1X2
                        </div>
                        <div style="font-size: 12px; font-weight: 700; color: #0f172a;">
                            {probs.get('home_win', 0):.1f}%
                        </div>
                        <div style="font-size: 10px; color: #64748b; margin: 2px 0;">
                            {probs.get('draw', 0):.1f}%
                        </div>
                        <div style="font-size: 12px; font-weight: 700; color: #0f172a;">
                            {probs.get('away_win', 0):.1f}%
                        </div>
                    </div>
                    
                    <!-- BTTS -->
                    <div style="
                        background: rgba(34,197,74,0.12);
                        padding: 10px;
                        border-radius: 8px;
                        text-align: center;
                    ">
                        <div style="font-size: 11px; color: #475569; font-weight: 600; margin-bottom: 4px;">
                            BTTS
                        </div>
                        <div style="font-size: 14px; font-weight: 700; color: #15803d;">
                            {btts:.1f}%
                        </div>
                    </div>
                    
                    <!-- Over 2.5 -->
                    <div style="
                        background: rgba(251,146,60,0.12);
                        padding: 10px;
                        border-radius: 8px;
                        text-align: center;
                    ">
                        <div style="font-size: 11px; color: #475569; font-weight: 600; margin-bottom: 4px;">
                            O/U 2.5
                        </div>
                        <div style="font-size: 12px; font-weight: 700; color: #0f172a;">
                            {over_2_5:.1f}%
                        </div>
                    </div>
                    
                    <!-- Score prédit -->
                    <div style="
                        background: rgba(168,85,247,0.12);
                        padding: 10px;
                        border-radius: 8px;
                        text-align: center;
                    ">
                        <div style="font-size: 11px; color: #475569; font-weight: 600; margin-bottom: 4px;">
                            Score
                        </div>
                        <div style="font-size: 16px; font-weight: 700; color: #7c3aed;">
                            {predicted_score}
                        </div>
                    </div>
                </div>
                
                <!-- Recommandation -->
                <div style="
                    margin-top: 10px;
                    padding: 8px;
                    background: rgba(15,23,42,0.2);
                    border-radius: 6px;
                    text-align: center;
                    font-weight: 600;
                    color: #0f172a;
                    font-size: 13px;
                ">
                    Recommandation: <strong>{recommendation}</strong>
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        else:
            st.info("🔄 Prédiction en cours de calcul...")
    
    except Exception as e:
        st.error(f"Erreur d'affichage: {str(e)}")


def render_live_matches_section(matches: list, title: str = "🔴 MATCHS EN DIRECT"):
    """
    Affiche une section complète de matchs en direct.
    
    Args:
        matches: Liste des matchs enrichis
        title: Titre de la section
    """
    if not matches:
        st.info("Aucun match en direct actuellement.")
        return
    
    st.markdown(f"### {title}")
    st.markdown(f"*{len(matches)} match{'s' if len(matches) > 1 else ''} en direct*")
    
    # Créer des colonnes pour filtrer les matchs
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        search = st.text_input("🔍 Chercher une équipe", "")
    
    with col2:
        sort_by = st.selectbox(
            "Trier par",
            ["Confiance", "Score", "Compétition"],
            label_visibility="collapsed"
        )
    
    with col3:
        show_predictions = st.checkbox("Voir les prédictions", value=True)
    
    # Filtrer les matchs
    filtered_matches = matches
    if search:
        search_lower = search.lower()
        filtered_matches = [
            m for m in matches
            if search_lower in m.get('home_team', '').lower()
            or search_lower in m.get('away_team', '').lower()
        ]
    
    # Trier
    if sort_by == "Confiance":
        filtered_matches.sort(
            key=lambda m: m.get('prediction', {}).get('confidence', 0),
            reverse=True
        )
    elif sort_by == "Score":
        filtered_matches.sort(
            key=lambda m: (
                m.get('current_score', {}).get('home', 0) +
                m.get('current_score', {}).get('away', 0)
            ),
            reverse=True
        )
    elif sort_by == "Compétition":
        filtered_matches.sort(
            key=lambda m: m.get('competition', 'ZZZ')
        )
    
    if not filtered_matches:
        st.warning("Aucun match ne correspond à votre recherche.")
        return
    
    # Afficher les matchs
    for i, match in enumerate(filtered_matches[:20]):  # Max 20 matchs
        render_live_match_card(match, show_stats=show_predictions)
    
    # Footer
    st.markdown(f"""
    <div style="
        text-align: center;
        padding: 12px;
        color: #94a3b8;
        font-size: 12px;
        margin-top: 16px;
    ">
        ⏰ Mise à jour: {datetime.now().strftime('%H:%M:%S')} | 
        {len(filtered_matches)} match{'s' if len(filtered_matches) > 1 else ''} affiché{'s' if len(filtered_matches) > 1 else ''}
    </div>
    """, unsafe_allow_html=True)


def render_live_matches_dashboard():
    """
    Affiche un dashboard complet de matchs live avec prédictions.
    À intégrer directement dans votre app.py.
    """
    st.markdown("---")
    st.markdown("## 🔴 MATCHS EN DIRECT AVEC PRÉDICTIONS IA")
    
    # Bouton de rafraîchissement
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col1:
        if st.button("🔄 Rafraîchir", use_container_width=True):
            st.rerun()
    
    with col2:
        limit = st.slider("Nombre de matchs", 5, 50, 20)
    
    with col3:
        auto_refresh = st.checkbox("Auto-refresh", value=False)
    
    # Récupérer les matchs
    with st.spinner("⏳ Chargement des matchs live..."):
        engine = get_engine()
        matches = engine.get_all_live_matches_with_predictions(limit=limit)
    
    if not matches:
        st.warning("Aucun match en direct pour le moment.")
        return
    
    # Afficher les matchs
    render_live_matches_section(matches)
    
    # Auto-refresh si activé
    if auto_refresh:
        st.info("♻️ Auto-refresh activé (30 secondes)")
        st.markdown("""
        <script>
        setTimeout(() => location.reload(), 30000);
        </script>
        """, unsafe_allow_html=True)


def render_live_stats_bar(match: dict):
    """
    Affiche une barre de statistiques live pour un match.
    
    Args:
        match: Données du match
    """
    live_stats = match.get('live_statistics', [])
    
    if not live_stats:
        return
    
    # Extraire les stats principales
    home_stats = {}
    away_stats = {}
    
    for stat in live_stats:
        team_id = stat.get('team_id')
        stat_type = stat.get('type', '').lower()
        value = stat.get('value', 0)
        
        if stat_type == 'possession':
            if team_id == match.get('home_team_id'):
                home_stats['possession'] = value
            else:
                away_stats['possession'] = value
        elif stat_type == 'shots':
            if team_id == match.get('home_team_id'):
                home_stats['shots'] = value
            else:
                away_stats['shots'] = value
        elif stat_type == 'shots_on_target':
            if team_id == match.get('home_team_id'):
                home_stats['shots_on_target'] = value
            else:
                away_stats['shots_on_target'] = value
    
    if not home_stats and not away_stats:
        return
    
    # Afficher les barres
    col1, col2, col3 = st.columns(3)
    
    with col1:
        possession_h = home_stats.get('possession', 0)
        possession_a = away_stats.get('possession', 0)
        
        st.markdown(f"""
        **Possession**
        - 🏠 {possession_h:.0f}%
        - ✈️ {possession_a:.0f}%
        """)
    
    with col2:
        shots_h = home_stats.get('shots', 0)
        shots_a = away_stats.get('shots', 0)
        
        st.markdown(f"""
        **Tirs**
        - 🏠 {shots_h:.0f}
        - ✈️ {shots_a:.0f}
        """)
    
    with col3:
        shots_on_h = home_stats.get('shots_on_target', 0)
        shots_on_a = away_stats.get('shots_on_target', 0)
        
        st.markdown(f"""
        **Tirs cadrés**
        - 🏠 {shots_on_h:.0f}
        - ✈️ {shots_on_a:.0f}
        """)


# Export public functions
__all__ = [
    'render_live_match_card',
    'render_live_matches_section',
    'render_live_matches_dashboard',
    'render_live_stats_bar',
]
