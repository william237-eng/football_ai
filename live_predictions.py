# ============================================================================
# LIVE PREDICTIONS MODULE
# Matchs en direct enrichis avec prédictions IA en temps réel
# ============================================================================

"""
Module pour récupérer les matchs en direct depuis l'API et les enrichir
avec des prédictions IA avancées.

Utilise SportMonks et Football-Data pour les données temps réel.
"""

import requests
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class LivePredictionEngine:
    """Moteur pour enrichir les matchs live avec prédictions IA."""
    
    def __init__(self, app_context=None):
        """
        Initialize with optional app context for API functions.
        
        Args:
            app_context: Module app.py pour accéder aux fonctions existantes
        """
        self.app = app_context
        self.cache = {}
    
    def fetch_live_matches(self, limit: int = 50) -> list:
        """
        Récupère tous les matchs en direct depuis l'API SportMonks.
        
        Args:
            limit: Nombre max de matchs à retourner
            
        Returns:
            Liste des matchs en direct
        """
        try:
            # Import au besoin pour éviter les dépendances circulaires
            from app import get_live_fixtures_sm, sportmonks_get
            
            # Récupérer les matchs en direct
            live_matches = get_live_fixtures_sm(limit=limit)
            
            if not live_matches:
                logger.warning("Aucun match en direct trouvé")
                return []
            
            logger.info(f"Trouvé {len(live_matches)} matchs en direct")
            return live_matches
            
        except Exception as e:
            logger.error(f"Erreur lors de la récupération des matchs live: {e}")
            return []
    
    def get_live_statistics(self, fixture_id: int) -> dict:
        """
        Récupère les statistiques en direct pour un match.
        
        Args:
            fixture_id: ID du match
            
        Returns:
            Dictionnaire avec les statistiques du match
        """
        try:
            from app import sportmonks_get
            
            # Récupérer les stats complètes du match
            data = sportmonks_get(
                f"/fixtures/{fixture_id}",
                params={'include': 'statistics,lineups,events,score,league'}
            )
            
            if not data:
                return {}
            
            fixture = data.get('data', {})
            
            # Extraire les statistiques
            stats = {
                'fixture_id': fixture_id,
                'status': fixture.get('status'),
                'minute': fixture.get('time', {}).get('minute'),
                'scores': fixture.get('scores', {}),
                'statistics': fixture.get('statistics', []),
                'lineups': fixture.get('lineups', []),
                'league': fixture.get('league', {}).get('data', {}),
                'updated_at': datetime.now().isoformat(),
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Erreur lors de la récupération des stats live: {e}")
            return {}
    
    def compute_live_prediction(self, match_data: dict) -> dict:
        """
        Crée une prédiction enrichie pour un match en direct.
        
        Combine:
        - Les données historiques des équipes
        - Les statistiques en direct
        - Le momentum du match
        - Les blessures/absences
        
        Args:
            match_data: Données du match
            
        Returns:
            Dictionnaire avec prédiction complète
        """
        try:
            from app import (
                get_team_stats_by_id,
                get_h2h_sm,
                compute_1x2,
                compute_btts,
                compute_over_under,
                full_score_distribution,
                super_prediction_engine,
            )
            
            home_team = match_data.get('home_team_name') or match_data.get('localTeam', {}).get('data', {}).get('name')
            away_team = match_data.get('away_team_name') or match_data.get('visitorTeam', {}).get('data', {}).get('name')
            home_id = match_data.get('home_team_id') or match_data.get('localteam_id')
            away_id = match_data.get('away_team_id') or match_data.get('visitorteam_id')
            comp_id = match_data.get('league_id') or match_data.get('league', {}).get('data', {}).get('id')
            
            prediction = {
                'match_id': match_data.get('id'),
                'home_team': home_team,
                'away_team': away_team,
                'status': match_data.get('status', 'NS'),
                'minute': match_data.get('minute', '-'),
                'current_score': {
                    'home': match_data.get('home_score') or match_data.get('scores', {}).get('localteam_score'),
                    'away': match_data.get('away_score') or match_data.get('scores', {}).get('visitorteam_score'),
                },
                'competition': match_data.get('competition_name') or match_data.get('league', {}).get('data', {}).get('name'),
                'updated_at': datetime.now().isoformat(),
            }
            
            # Récupérer les stats d'équipe si disponibles
            home_stats = None
            away_stats = None
            if home_id and comp_id:
                home_stats = get_team_stats_by_id(home_id, comp_id)
            if away_id and comp_id:
                away_stats = get_team_stats_by_id(away_id, comp_id)
            
            # Récupérer les stats live
            live_stats = match_data.get('live_statistics', {})
            
            # Si on a les stats nécessaires, créer une prédiction
            if home_stats and away_stats:
                result = super_prediction_engine(
                    home_stats,
                    away_stats,
                    live_stats=live_stats,
                    home_name=home_team,
                    away_name=away_team
                )
                
                if result:
                    prediction.update(result)
                    prediction['has_prediction'] = True
                else:
                    prediction['has_prediction'] = False
            else:
                prediction['has_prediction'] = False
                logger.debug(f"Pas assez de stats pour prédiction: {home_team} vs {away_team}")
            
            return prediction
            
        except Exception as e:
            logger.error(f"Erreur lors du calcul de prédiction: {e}")
            return {
                'has_prediction': False,
                'error': str(e)
            }
    
    def enrich_live_match(self, match: dict) -> dict:
        """
        Enrichit un match en direct avec toutes les données et prédictions.
        
        Args:
            match: Données du match brutes
            
        Returns:
            Match enrichi avec stats et prédictions
        """
        try:
            # Ajouter les stats live
            fixture_id = match.get('id')
            live_stats = self.get_live_statistics(fixture_id) if fixture_id else {}
            match['live_statistics'] = live_stats.get('statistics', [])
            match['live_status'] = live_stats.get('status')
            
            # Créer la prédiction
            prediction = self.compute_live_prediction(match)
            match['prediction'] = prediction
            
            # Ajouter les métadonnées
            match['enriched'] = True
            match['enriched_at'] = datetime.now().isoformat()
            
            return match
            
        except Exception as e:
            logger.error(f"Erreur lors de l'enrichissement du match: {e}")
            match['enriched'] = False
            match['enrichment_error'] = str(e)
            return match
    
    def get_all_live_matches_with_predictions(self, limit: int = 50) -> list:
        """
        Récupère TOUS les matchs en direct enrichis avec prédictions.
        
        C'est la fonction principale à utiliser!
        
        Args:
            limit: Nombre max de matchs
            
        Returns:
            Liste de matchs enrichis prêts pour l'affichage
        """
        try:
            # 1. Récupérer les matchs en direct
            live_matches = self.fetch_live_matches(limit=limit)
            
            if not live_matches:
                logger.warning("Aucun match en direct trouvé")
                return []
            
            logger.info(f"Enrichissement de {len(live_matches)} matchs...")
            
            # 2. Enrichir chaque match avec stats et prédictions
            enriched_matches = []
            for i, match in enumerate(live_matches):
                enriched = self.enrich_live_match(match)
                enriched_matches.append(enriched)
                
                # Log progress
                if (i + 1) % 5 == 0:
                    logger.info(f"Enrichi {i + 1}/{len(live_matches)} matchs")
            
            logger.info(f"Enrichissement terminé: {len(enriched_matches)} matchs prêts")
            
            # 3. Trier par confiance de prédiction (plus haute en premier)
            enriched_matches.sort(
                key=lambda m: m.get('prediction', {}).get('confidence', 0),
                reverse=True
            )
            
            return enriched_matches
            
        except Exception as e:
            logger.error(f"Erreur lors de l'enrichissement global: {e}")
            return []
    
    def format_prediction_summary(self, prediction: dict) -> dict:
        """
        Formate une prédiction pour l'affichage.
        
        Args:
            prediction: Données de prédiction brutes
            
        Returns:
            Dictionnaire formaté prêt pour l'UI
        """
        if not prediction.get('has_prediction'):
            return {
                'has_prediction': False,
                'message': 'Prédiction non disponible'
            }
        
        try:
            # 1X2 Probabilities
            probs = prediction.get('oneXtwo', {})
            home_win = probs.get('home', 0)
            draw = probs.get('draw', 0)
            away_win = probs.get('away', 0)
            
            # Déterminer le favori
            max_prob = max(home_win, draw, away_win)
            if home_win == max_prob:
                favorite = 'HOME'
                favorite_label = prediction.get('home_team', 'Équipe A')
            elif away_win == max_prob:
                favorite = 'AWAY'
                favorite_label = prediction.get('away_team', 'Équipe B')
            else:
                favorite = 'DRAW'
                favorite_label = 'Match Nul'
            
            # BTTS et Over/Under
            btts = prediction.get('btts', 0)
            thresholds = prediction.get('thresholds', {})
            over_2_5 = thresholds.get(2.5, 0)
            
            # Confiance et recommandation
            confidence = prediction.get('confidence', 50)
            recommendation = prediction.get('recommendation', 'MEDIUM')
            
            # Score prédit
            predicted_score = prediction.get('predicted_score', '1-1')
            
            return {
                'has_prediction': True,
                'favorite': favorite,
                'favorite_label': favorite_label,
                'probabilities': {
                    'home_win': round(home_win, 1),
                    'draw': round(draw, 1),
                    'away_win': round(away_win, 1),
                },
                'btts': round(btts, 1),
                'over_2_5': round(over_2_5, 1),
                'under_2_5': round(100 - over_2_5, 1),
                'confidence': round(confidence, 1),
                'recommendation': recommendation,
                'predicted_score': predicted_score,
                'recommendation_color': self._get_recommendation_color(recommendation),
                'confidence_color': self._get_confidence_color(confidence),
            }
        except Exception as e:
            logger.error(f"Erreur lors du formatage de la prédiction: {e}")
            return {'has_prediction': False, 'error': str(e)}
    
    @staticmethod
    def _get_recommendation_color(recommendation: str) -> str:
        """Retourne la couleur pour une recommandation."""
        colors = {
            'SAFE': '#22c55e',      # Green
            'MEDIUM': '#f59e0b',    # Amber
            'RISKY': '#ef4444',     # Red
        }
        return colors.get(recommendation, '#64748b')
    
    @staticmethod
    def _get_confidence_color(confidence: float) -> str:
        """Retourne la couleur basée sur la confiance."""
        if confidence >= 75:
            return '#0ea5a4'        # Teal (très confiant)
        elif confidence >= 60:
            return '#3b82f6'        # Blue (confiant)
        elif confidence >= 45:
            return '#f59e0b'        # Amber (moyennement confiant)
        else:
            return '#ef4444'        # Red (pas confiant)


# Instance globale
_engine = None


def get_engine(app_context=None):
    """Récupère ou crée l'instance globale du moteur."""
    global _engine
    if _engine is None:
        _engine = LivePredictionEngine(app_context)
    return _engine


def get_live_matches_with_predictions(limit: int = 50) -> list:
    """
    Fonction publique pour récupérer tous les matchs live avec prédictions.
    
    Utilisation:
        matches = get_live_matches_with_predictions(limit=20)
        for match in matches:
            print(f"{match['home_team']} vs {match['away_team']}")
            print(f"Prédiction: {match['prediction']}")
    """
    engine = get_engine()
    return engine.get_all_live_matches_with_predictions(limit=limit)
