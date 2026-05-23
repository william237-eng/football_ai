# ============================================================================
# EXEMPLE: PAGE MATCHS EN DIRECT AVEC PRÉDICTIONS
# ============================================================================

"""
Exemple complet montrant comment utiliser les matchs live avec prédictions.

Pour tester:
1. Dans votre app.py principal, ajoutez:
   
   from live_predictions_ui import render_live_matches_dashboard
   
   # Puis dans votre layout Streamlit:
   render_live_matches_dashboard()

2. Ou exécutez ce fichier directement:
   streamlit run live_matches_example.py
"""

import streamlit as st
from datetime import datetime
from live_predictions import get_live_matches_with_predictions
from live_predictions_ui import (
    render_live_matches_section,
    render_live_match_card,
    render_live_stats_bar,
)


# Configuration Streamlit
st.set_page_config(
    page_title="⚽ Live Matches with AI Predictions",
    page_icon="🔴",
    layout="wide",
    initial_sidebar_state="expanded",
)

# CSS personnalisé
st.markdown("""
<style>
    .live-indicator {
        animation: pulse 1s infinite;
        display: inline-block;
    }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.5; }
    }
    
    .prediction-card {
        border-radius: 12px;
        overflow: hidden;
    }
    
    @media (max-width: 768px) {
        .stats-grid {
            grid-template-columns: repeat(2, 1fr) !important;
        }
    }
</style>
""", unsafe_allow_html=True)


def main():
    """Application principale."""
    
    # ========================================================================
    # HEADER
    # ========================================================================
    
    st.markdown("""
    <div style="text-align: center; margin-bottom: 32px;">
        <div style="font-size: 48px; margin-bottom: 8px;">
            <span class="live-indicator">🔴</span> MATCHS EN DIRECT
        </div>
        <div style="font-size: 16px; color: #64748b;">
            Prédictions IA en temps réel • Toutes les compétitions mondiales
        </div>
        <div style="font-size: 12px; color: #94a3b8; margin-top: 8px;">
            ⏰ {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # ========================================================================
    # SIDEBAR: CONTRÔLES
    # ========================================================================
    
    with st.sidebar:
        st.markdown("### ⚙️ PARAMÈTRES")
        
        # Nombre de matchs
        limit = st.slider(
            "Nombre de matchs à afficher",
            min_value=5,
            max_value=50,
            value=20,
            step=5,
            help="Plus de matchs = plus de temps de chargement"
        )
        
        # Auto-refresh
        auto_refresh = st.checkbox(
            "🔄 Auto-refresh",
            value=False,
            help="Rafraîchir automatiquement chaque 30 secondes"
        )
        
        # Filtre de compétition
        st.markdown("---")
        st.markdown("### 🏆 FILTRES")
        
        show_all = st.checkbox(
            "Toutes les compétitions",
            value=True
        )
        
        if not show_all:
            competition_filter = st.text_input(
                "Filtrer par compétition",
                placeholder="ex: Premier League"
            )
        else:
            competition_filter = None
        
        # Options d'affichage
        st.markdown("---")
        st.markdown("### 👁️ AFFICHAGE")
        
        show_predictions = st.checkbox(
            "Afficher les prédictions",
            value=True
        )
        
        show_stats = st.checkbox(
            "Afficher les stats live",
            value=True
        )
        
        detail_level = st.radio(
            "Niveau de détail",
            ["Compact", "Normal", "Détaillé"],
            help="Quantité d'information affichée"
        )
        
        st.markdown("---")
        
        # Informations
        st.markdown("### ℹ️ INFO")
        st.info("""
        **Comment ça marche:**
        
        1. **Récupération** des matchs en direct via SportMonks
        2. **Enrichissement** avec les stats temps réel
        3. **Prédictions** IA basées sur les données historiques
        4. **Affichage** des probas 1X2, BTTS, Over/Under
        5. **Recommandations** de confiance
        """)
    
    # ========================================================================
    # MAIN CONTENT
    # ========================================================================
    
    # Bouton de rafraîchissement
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("🔄 Rafraîchir maintenant", use_container_width=True):
            st.rerun()
    
    with col2:
        if st.button("📊 Statistiques", use_container_width=True):
            st.session_state.show_stats = not st.session_state.get('show_stats', False)
    
    with col3:
        if st.button("💾 Exporter", use_container_width=True):
            st.info("Export disponible bientôt")
    
    with col4:
        st.metric("Rafraîchir chaque", "30s" if auto_refresh else "Manuel")
    
    st.markdown("---")
    
    # ========================================================================
    # CHARGEMENT DES MATCHS
    # ========================================================================
    
    with st.spinner("⏳ Chargement des matchs en direct avec prédictions..."):
        try:
            # Récupérer les matchs
            matches = get_live_matches_with_predictions(limit=limit)
            
            if not matches:
                st.warning("""
                ⚠️ Aucun match en direct actuellement.
                
                Vérifiez votre connexion ou revenez plus tard!
                """)
                return
            
            # Filtrer par compétition si nécessaire
            if not show_all and competition_filter:
                matches = [
                    m for m in matches
                    if competition_filter.lower() in m.get('competition', '').lower()
                ]
            
            st.success(f"✓ {len(matches)} match(s) chargé(s)")
            
        except Exception as e:
            st.error(f"Erreur lors du chargement: {str(e)}")
            return
    
    # ========================================================================
    # AFFICHAGE DES MATCHS
    # ========================================================================
    
    # Vue compacte
    if detail_level == "Compact":
        # Tableau de vue rapide
        st.markdown("### 📋 Vue rapide")
        
        table_data = []
        for match in matches[:10]:
            table_data.append({
                "🕐": f"{match.get('minute', '-')}'",
                "Équipe domicile": match.get('home_team', 'N/A'),
                "Score": f"{match.get('current_score', {}).get('home', 0)}-{match.get('current_score', {}).get('away', 0)}",
                "Équipe extérieure": match.get('away_team', 'N/A'),
                "Compétition": match.get('competition', 'N/A'),
                "Confiance IA": f"{match.get('prediction', {}).get('confidence', 0):.0f}%",
            })
        
        st.dataframe(table_data, use_container_width=True, hide_index=True)
    
    # Vue normale (par défaut)
    elif detail_level == "Normal":
        for i, match in enumerate(matches):
            col1, col2 = st.columns([3, 1])
            
            with col1:
                render_live_match_card(match, show_stats=show_stats)
            
            with col2:
                # Bonus info
                pred = match.get('prediction', {})
                conf = pred.get('confidence', 0)
                
                # Jauge de confiance
                st.metric(
                    "Confiance",
                    f"{conf:.0f}%",
                    help="Plus haut = plus fiable"
                )
                
                # Recommandation
                rec = pred.get('recommendation', 'N/A')
                rec_color = {
                    'SAFE': '🟢',
                    'MEDIUM': '🟡',
                    'RISKY': '🔴',
                }.get(rec, '⚪')
                
                st.markdown(f"**{rec_color} {rec}**")
    
    # Vue détaillée
    else:  # detail_level == "Détaillée"
        tabs = st.tabs([f"Match {i+1}" for i in range(min(len(matches), 10))])
        
        for tab_idx, tab in enumerate(tabs):
            with tab:
                if tab_idx < len(matches):
                    match = matches[tab_idx]
                    
                    # Infos principales
                    render_live_match_card(match, show_stats=True)
                    
                    # Stats live
                    if show_stats:
                        st.markdown("### 📊 Statistiques en direct")
                        render_live_stats_bar(match)
                    
                    # Données brutes (debug)
                    with st.expander("📋 Données brutes (debug)"):
                        st.json(match)
    
    # ========================================================================
    # FOOTER
    # ========================================================================
    
    st.markdown("---")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Matchs affichés", len(matches))
    
    with col2:
        avg_confidence = sum(m.get('prediction', {}).get('confidence', 0) for m in matches) / len(matches) if matches else 0
        st.metric("Confiance moyenne", f"{avg_confidence:.0f}%")
    
    with col3:
        live_count = sum(1 for m in matches if m.get('status', '').upper() in ['LIVE', 'IN_PLAY', 'INPLAY'])
        st.metric("Matchs en cours", live_count)
    
    # Auto-refresh
    if auto_refresh:
        st.markdown("""
        <div style="text-align: center; color: #94a3b8; font-size: 12px; margin-top: 16px;">
            🔄 Auto-refresh activé • Nouvelle mise à jour dans 30 secondes
        </div>
        <script>
        setTimeout(() => {
            window.parent.document.querySelector('[data-testid="stDecoration"]').click();
        }, 30000);
        </script>
        """, unsafe_allow_html=True)
    
    st.markdown(f"""
    <div style="text-align: center; color: #94a3b8; font-size: 11px; margin-top: 16px;">
        ⏰ Dernière mise à jour: {datetime.now().strftime('%H:%M:%S')} | 
        Data from: SportMonks & Football-Data APIs | 
        Predictions: AI Engine v2.0
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
