# 🚀 QUICK START: MATCHS LIVE EN 30 SECONDES

## Étape 1: Copier cette ligne dans votre terminal

```bash
cd c:\Users\william\football_ai && streamlit run live_matches_example.py
```

✨ **BOOM!** Vous verrez les matchs en direct avec les prédictions IA!

---

## Étape 2 (Optionnel): Intégrer dans app.py

Ouvrez `app.py` et ajoutez:

```python
# À l'import (haut du fichier)
from live_predictions_ui import render_live_matches_dashboard

# Dans votre app (où vous voulez les matchs live)
render_live_matches_dashboard()
```

**C'est tout!** 🎉

---

## 3 Fichiers Clés Créés

| Fichier | Rôle | Utilisez si |
|---------|------|------------|
| **live_predictions.py** | Moteur qui récupère et prédit | Vous voulez les données brutes |
| **live_predictions_ui.py** | Interface Streamlit | Vous voulez afficher proprement |
| **live_matches_example.py** | Application de démo | Vous voulez voir immédiatement |

---

## 📊 Ce que Vous Verrez

```
🔴 MATCHS EN DIRECT

Liverpool vs Manchester City
🟢 Score: 2-1 • 45' • LIVE

🤖 PRÉDICTIONS IA
━━━━━━━━━━━━━━━━━━━━
Favori: ⭐ Liverpool
Confiance: 78% 

  1X2          BTTS      O/U 2.5    Score
45.2% 28.5%   62.5%    71.2%     2-1
26.3%

Recommandation: SAFE ✅
```

---

## 🎯 Cela Inclut:

✅ **Matchs en direct** depuis l'API SportMonks  
✅ **Prédictions IA** en temps réel  
✅ **Statistiques live** (possession, tirs, etc)  
✅ **Interface responsive** (mobile/tablet/desktop)  
✅ **Recherche & filtres** (par équipe, compétition)  
✅ **Auto-refresh** (toutes les 30 secondes)  
✅ **Design pro** avec couleurs intelligentes  

---

## 💡 Exemples d'Utilisation

### Juste afficher les matchs
```python
from live_predictions_ui import render_live_matches_dashboard
render_live_matches_dashboard()
```

### Récupérer les données
```python
from live_predictions import get_live_matches_with_predictions
matches = get_live_matches_with_predictions(limit=20)
print(f"Found {len(matches)} live matches")
```

### Afficher UN seul match
```python
from live_predictions_ui import render_live_match_card
from live_predictions import get_live_matches_with_predictions

matches = get_live_matches_with_predictions(limit=1)
render_live_match_card(matches[0])
```

---

## 📋 Structure des Données

Chaque match contient:
- ⚽ Équipes et score actuel
- 🕐 Minute et statut du match
- 🤖 Prédictions IA (favori, confiance, probabilités)
- 📊 Statistiques live (possession, tirs, etc)
- 🏆 Compétition

Exemple:
```json
{
  "home_team": "Liverpool",
  "away_team": "Manchester City",
  "current_score": {"home": 2, "away": 1},
  "minute": "45",
  "prediction": {
    "favorite_label": "Liverpool",
    "confidence": 78.5,
    "predicted_score": "2-1",
    "recommendation": "SAFE"
  }
}
```

---

## 🔗 Fichiers Connexes

Lisez pour plus de détails:
- **LIVE_INTEGRATION.md** - Guide complet d'intégration
- **LIVE_SYSTEM_SUMMARY.md** - Vue d'ensemble du système
- **live_matches_example.py** - Exemple complet (bonus: lancez-le!)

---

## ⚠️ Important

- ✅ Vérifiez que vos clés API sont dans `config.py`
- ✅ Première exécution: 30-60s (appels API)
- ✅ Appels suivants: 5-10s (cache activé)
- ✅ Max 50 matchs pour éviter les timeouts

---

## 🎬 GO!

```bash
streamlit run live_matches_example.py
```

Voilà! ⚽✨

Pour l'intégration complète, consultez LIVE_INTEGRATION.md
