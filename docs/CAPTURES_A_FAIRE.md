# Captures d'écran à faire — présentation v2

Déposer chaque fichier dans `docs/captures/` avec exactement ce nom, puis relancer `python scripts/make_deck.py` : la capture remplace le cadre gris. Lancer d'abord tous les services avec `.\demarrer.ps1` (racine du dépôt).

| Slide | Fichier | État | Ce qu'il faut montrer | Commande pour lancer le service |
|---|---|---|---|---|
| 14 | `mlflow_registre.png` | fournie | Registre MLflow : modèle « ventes », 18 versions, alias champion ; ventes-flaml et ventes-h2o | `mlflow server --host 127.0.0.1 --port 5000 --workers 1 puis http://127.0.0.1:5000 > Model registry` |
| 19 | `tableau_surveillance.png` | fournie | Page /tableau-de-bord de l'API : une ligne par cycle, alertes en rouge (reports/surveillance.csv) | `API lancée (.\demarrer.ps1) puis https://127.0.0.1:8001/tableau-de-bord` |
