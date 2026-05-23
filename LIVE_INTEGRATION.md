# 🔴 MATCHS EN DIRECT AVEC PRÉDICTIONS IA
## Guide d'Intégration Rapide

---

## 📦 Fichiers Créés

| Fichier | Rôle | Lignes |
|---------|------|-------|
| **live_predictions.py** | Moteur pour récupérer les matchs et les prédictions | 400+ |
| **live_predictions_ui.py** | Composants UI Streamlit pour afficher les matchs | 350+ |
| **live_matches_example.py** | Exemple complet d'application | 400+ |
| **LIVE_INTEGRATION.md** | Ce fichier - Guide d'intégration | - |

---

## 🚀 DÉMARRAGE RAPIDE (2 MINUTES)

### Option 1: Exécuter l'exemple directement

```bash
cd c:\Users\william\football_ai
streamlit run live_matches_example.py
```

✅ Vous verrez immédiatement les matchs en direct avec les prédictions!

### Option 2: Intégrer dans votre app.py

Ajoutez ces lignes dans votre `app.py`:

```python
# En haut du fichier, avec les autres imports
from live_predictions_ui import render_live_matches_dashboard

# Dans votre layout Streamlit (où vous voulez afficher les matchs live)
render_live_matches_dashboard()
```

C'est tout! ✨

---

## 🎯 CAS D'USAGE

### A. Afficher UNE section de matchs live

```python
from live_predictions_ui import render_live_matches_section
from live_predictions import get_live_matches_with_predictions

# Récupérer les matchs
matches = get_live_matches_with_predictions(limit=20)

# Afficher
render_live_matches_section(matches, title="🔴 MATCHS EN DIRECT")
```

### B. Afficher UN SEUL match avec ses prédictions

```python
from live_predictions_ui import render_live_match_card
from live_predictions import get_live_matches_with_predictions

# Récupérer les matchs
matches = get_live_matches_with_predictions(limit=1)

# Afficher le premier
if matches:
    render_live_match_card(matches[0], show_stats=True)
```

### C. Utiliser directement le moteur

```python
from live_predictions import get_engine

# Récupérer l'engine
engine = get_engine()

# Récupérer les matchs
matches = engine.get_all_live_matches_with_predictions(limit=50)

# Accéder aux données
for match in matches:
    print(f"{match['home_team']} vs {match['away_team']}")
    print(f"Score: {match['current_score']['home']}-{match['current_score']['away']}")
    print(f"Minute: {match['minute']}'")
    
    pred = match['prediction']
    if pred['has_prediction']:
        print(f"Favori: {pred['favorite_label']}")
        print(f"Confiance: {pred['confidence']:.0f}%")
        print(f"Score prédit: {pred['predicted_score']}")
```

---

## 📊 STRUCTURE DES DONNÉES

Chaque match enrichi contient:

```python
{
    # Infos de base
    'match_id': 12345,
    'home_team': 'Liverpool',
    'away_team': 'Manchester City',
    'status': 'LIVE',
    'minute': '45',
    'competition': 'Premier League',
    
    # Score actuel
    'current_score': {
        'home': 2,
        'away': 1,
    },
    
    # PRÉDICTIONS IA ⭐
    'prediction': {
        'has_prediction': True,
        'confidence': 78.5,
        'favorite': 'HOME',
        'favorite_label': 'Liverpool',
        'recommendation': 'SAFE',
        'predicted_score': '2-1',
        
        # Probabilités 1X2
        'oneXtwo': {
            'home': 45.2,
            'draw': 28.5,
            'away': 26.3,
        },
        
        # Autres prédictions
        'btts': 62.5,  # Both Teams To Score %
        'thresholds': {
            2.5: 71.2,  # Over 2.5 %
        },
    },
    
    # Statistiques live
    'live_statistics': [...],
    
    # Métadonnées
    'enriched': True,
    'enriched_at': '2026-05-23T14:30:45',
}
```

---

## 🎨 COMPOSANTS UI DISPONIBLES

### 1. Dashboard Complet

```python
from live_predictions_ui import render_live_matches_dashboard

render_live_matches_dashboard()
```

✨ Affiche tout: recherche, filtres, tris, prédictions, stats, auto-refresh

### 2. Section de matchs

```python
from live_predictions_ui import render_live_matches_section

render_live_matches_section(matches, title="Mes matchs live")
```

🎯 Affiche les matchs en liste avec recherche et filtres

### 3. Carte simple de match

```python
from live_predictions_ui import render_live_match_card

render_live_match_card(match, show_stats=True)
```

📍 Affiche UN match avec ses prédictions

### 4. Barre de stats

```python
from live_predictions_ui import render_live_stats_bar

render_live_stats_bar(match)
```

📊 Affiche possession, tirs, tirs cadrés

---

## 🔧 CUSTOMISATION

### Changer le nombre de matchs

```python
# Afficher seulement 10 matchs
matches = get_live_matches_with_predictions(limit=10)

# Afficher 50 matchs
matches = get_live_matches_with_predictions(limit=50)
```

### Filtrer les matchs

```python
matches = get_live_matches_with_predictions(limit=50)

# Garder seulement la Premier League
premier_league = [m for m in matches if 'Premier League' in m['competition']]

# Garder seulement les matchs avec haute confiance
high_confidence = [m for m in matches if m['prediction']['confidence'] > 70]

# Garder seulement les matchs LIVE
live_only = [m for m in matches if m['status'].upper() in ['LIVE', 'IN_PLAY']]
```

### Trier les matchs

```python
# Par confiance (décroissant)
matches.sort(key=lambda m: m['prediction']['confidence'], reverse=True)

# Par nombre de buts
matches.sort(
    key=lambda m: m['current_score']['home'] + m['current_score']['away'],
    reverse=True
)

# Par compétition
matches.sort(key=lambda m: m['competition'])
```

---

## 📱 RESPONSIVITÉ

Tous les composants sont automatiquement responsifs:
- ✅ Desktop (1920px+)
- ✅ Tablet (768px+)
- ✅ Mobile (375px+)
- ✅ Dark mode (automatique)

Aucune configuration nécessaire!

---

## ⚡ PERFORMANCE

### Mise en cache

- Les matchs live sont mis en cache **30 secondes**
- Les stats d'équipe sont mises en cache **1 heure**
- Les compétitions sont mises en cache **24 heures**

### Optimisations automatiques

- ✅ Requêtes API minimales
- ✅ Affichage progressif
- ✅ Lazy loading des stats
- ✅ Fallback sur données en cache

---

## 🐛 DÉPANNAGE

### Problème: Aucun match trouvé

**Solution:**
```python
# Vérifier que l'API est accessible
from live_predictions import get_engine
engine = get_engine()

# Essayer avec un limit plus bas
matches = engine.get_all_live_matches_with_predictions(limit=5)

# Vérifier les logs
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Problème: Prédictions non disponibles

Cela peut arriver si:
- Les stats historiques de l'équipe ne sont pas disponibles
- La compétition est trop nouvelle
- Les données de l'API sont incomplètes

**Solution:**
```python
# Vérifier si la prédiction est disponible
if match['prediction']['has_prediction']:
    # Afficher
    print(match['prediction'])
else:
    # Score actuel seulement
    print(f"Score: {match['current_score']}")
```

### Problème: Erreur d'API

Vérifier que:
1. ✅ Les clés API sont configurées dans `config.py`
2. ✅ La connexion internet fonctionne
3. ✅ Les limites de taux d'appel ne sont pas dépassées
4. ✅ Les serveurs d'API sont opérationnels

---

## 📈 PROCHAINES ÉTAPES

Vous pouvez maintenant:

1. **Intégrer** dans votre app.py
2. **Tester** avec vos données réelles
3. **Customiser** les couleurs et mise en page
4. **Ajouter** des filtres additionnels
5. **Déployer** en production

---

## 🎓 EXEMPLES COMPLETS

### Exemple 1: Dashboard simple

```python
import streamlit as st
from live_predictions_ui import render_live_matches_dashboard

st.set_page_config(page_title="Live Matches", layout="wide")

st.markdown("# 🔴 Matchs en Direct")

render_live_matches_dashboard()
```

**Lancez:**
```bash
streamlit run app.py
```

### Exemple 2: Page personnalisée

```python
import streamlit as st
from live_predictions import get_live_matches_with_predictions
from live_predictions_ui import render_live_match_card

st.set_page_config(page_title="Top Matches", layout="wide")

st.markdown("# Top 10 Matches avec IA")

# Récupérer les matchs
matches = get_live_matches_with_predictions(limit=50)

# Filtrer les plus confidentiels
top_matches = sorted(
    matches,
    key=lambda m: m['prediction']['confidence'],
    reverse=True
)[:10]

# Afficher
for match in top_matches:
    render_live_match_card(match, show_stats=True)
```

### Exemple 3: Données brutes (API)

```python
import streamlit as st
from live_predictions import get_live_matches_with_predictions

matches = get_live_matches_with_predictions(limit=5)

# Afficher en JSON
st.json(matches)
```

---

## 📝 NOTES IMPORTANTES

1. **Première exécution:** Peut prendre 30-60 secondes (appels API)
2. **Auto-refresh:** Ajoute de la charge serveur, utilisez avec modération
3. **Limites d'API:** SportMonks (100 req/h), Football-Data (10 req/min)
4. **Cache:** Améliore beaucoup les performances
5. **Production:** Testez avec des limites de 20-30 matchs max

---

## 🌟 BONUS: Intégration Complète

Pour ajouter tout cela à votre app.py existant en 2 minutes:

```python
# app.py

import streamlit as st

# ... vos imports existants ...

from live_predictions_ui import render_live_matches_dashboard

# ... votre code existant ...

# Ajouter cette section où vous voulez les matchs live
st.markdown("---")
render_live_matches_dashboard()

# ... reste de votre app ...
```

Boom! 💥 Vous avez les matchs en direct avec prédictions!

---

**Version:** 1.0  
**Date:** 23 Mai 2026  
**Status:** ✅ Production Ready

Bon match! ⚽
