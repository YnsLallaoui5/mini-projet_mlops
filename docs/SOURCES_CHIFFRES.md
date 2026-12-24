# Sources des chiffres — présentation v2

Chaque chiffre affiché sur une slide, avec sa source. `chiffres_calcules.json` est produit par `scripts/figures_soutenance.py` à partir de `data/`, `reports/` et `models/model.pkl` (mêmes fonctions que le pipeline : `src/metriques.py`). Revérifications faites le 2026-12-17 :

- WMAPE recalculé avec le modèle : validation 8,35 %, test 6,89 % (identiques à `reports/metrics.json`) ;
- marges k recalculées sur la validation : 0 % et +17 % (identiques à `metrics.json`) ;
- **correction** : le modèle a **30 variables** (`src/variables.py`, `n_features_in_ = 30`) ; le « 63 » de l'ancienne présentation et des fiches PDF est le nombre de feuilles par arbre (`num_leaves`) ;
- **correction** : la croissance brute (+90 %) est faussée par des mois non enregistrés (PRODUCE, BEVERAGES) ; le chiffre affiché (+24 %) est mesuré sur 47 magasins et 17 rayons enregistrés en continu.

| Slide | Chiffre | Source |
|---|---|---|
| 1 | −33,6 % de coût | reports/metrics.json → gain_pct_test = 0,3356 |
| 3 | 54 magasins × 33 rayons | reports/exploration.json → magasins, rayons |
| 3 | 2 MAD ; 3 MAD ; 0,3 MAD | params.yaml → cout.rupture, invendu_perissable, invendu_non_perissable |
| 3 | 8,63 % | reports/baseline.json → test.wmape = 0,0863 |
| 3 | WMAPE ≤ 7,3 % | params.yaml → validation.seuil_wmape = 0,073 |
| 3 | Coût −10 % | params.yaml → validation.gain_cout_min = 0,10 |
| 4 | 3 000 888 lignes ; 2013 à 2017 | reports/exploration.json → lignes, premiere_date 2013-01-01, derniere_date 2017-08-15 |
| 4 | train.csv : 3 000 888 lignes | docs/figures/chiffres_calcules.json → fichiers (compté par scripts/figures_soutenance.py) |
| 4 | stores.csv : 54 lignes | docs/figures/chiffres_calcules.json → fichiers (compté par scripts/figures_soutenance.py) |
| 4 | holidays_events.csv : 350 lignes | docs/figures/chiffres_calcules.json → fichiers (compté par scripts/figures_soutenance.py) |
| 4 | oil.csv : 1 218 lignes | docs/figures/chiffres_calcules.json → fichiers (compté par scripts/figures_soutenance.py) |
| 4 | transactions.csv : 83 488 lignes | docs/figures/chiffres_calcules.json → fichiers (compté par scripts/figures_soutenance.py) |
| 4 | 1 729 séries ; 175 semaines ; 259 394 lignes | chiffres_calcules.json → ventes_hebdo (data/prepared/ventes_hebdo.parquet) ; identique à exploration.json → series_hebdo, semaines, lignes_hebdo |
| 4 | transactions non utilisé | CADRAGE.md, tableau des fichiers (« inconnu au moment de la commande ») |
| 5 | +24 % en 3 ans (47 magasins, 17 rayons) | chiffres_calcules.json → ventes_hebdo.croissance = 0,2412 et perimetre_croissance (13 premières contre 13 dernières semaines) |
| 5 | 3 rayons = 65 % | chiffres_calcules.json → part_top3 = 0,6473 (GROCERY I 30,6 %, BEVERAGES 21,0 %, PRODUCE 13,2 %) |
| 6 | Magasin 18 : 110 jours | reports/exploration.json → magasin_18_fermeture (2016-08-15 → 2016-12-02), jours_fermes_autres_par_magasin['18'] = 110 |
| 6 | 3 869 jours ; 248 843 lignes | reports/exploration.json → jours_fermes_periode_etude, lignes_zero_run_56j_periode_etude |
| 6 | départ au 7 avril 2014 ; promo absente avant avril 2014 | params.yaml → donnees.debut = 2014-04-07 ; exploration.json → promo_non_nulle_avant_2014_04 = 0 |
| 7 | Entraînement jusqu'au 23/04/2017 ; validation 8 semaines ; test 8 semaines | params.yaml → decoupage ; reports/baseline.json → validation.du 2017-04-24, test.du 2017-06-19 |
| 7 | 2 MAD ; 3 ; 0,3 MAD | params.yaml → cout |
| 7 | Exemple : DAIRY, magasin 44, 15 996 vendus ; règle 18 082 ; modèle 16 993 | reports/explicabilite.json → cas (ventes_reelles, regle_4_semaines = 18081,5, prevision = 16993,3) ; recalculé dans chiffres_calcules.json → exemple |
| 7 | 2 086 et 997 en trop ; 6 256 et 2 992 MAD | chiffres_calcules.json → exemple (src/metriques.cout_mad, DAIRY périssable, k = 0) |
| 8 | TP1 à TP11 ; lundi 6 h | CLAUDE.md (tableau des TP) et docs/INVENTAIRE_TP.md ; cron « 0 6 * * 1 » : README.md (déploiement Prefect hebdo) |
| 9 | 6 étapes ; 18 versions | dvc.yaml → stages prepare, baseline, features, train, evaluate, sensibilite ; mlflow.db → model_versions (ventes : 18) |
| 9 | 30 entraînements ; 15 demandés | mlflow.db → expériences ventes (22 runs) + ventes-j2 (8) ; sujet : au moins 15 exécutions |
| 10 | 8,63 % ; 8,95 % ; 7,75 % ; 6,89 % ; objectif 7,3 % | baseline.json, flaml.json, h2o.json, metrics.json → test.wmape ; params.yaml → validation.seuil_wmape |
| 11 | 30 variables | src/variables.py → VARIABLES (30) ; models/model.pkl → n_features_in_ = 30 |
| 11 | k = 0 % et +17 % | reports/metrics.json → k_commande ; recalculé sur la validation : chiffres_calcules.json → k_validation |
| 11 | 2 MAD ; 0,3 MAD ; 3 MAD | params.yaml → cout |
| 12 | −20 % ; −26 % sur le frais | chiffres_calcules.json → reduction_erreur = 0,2016, reduction_erreur_frais (metrics.json et baseline.json) |
| 12 | 8,63 → 6,89 % ; frais 6,01 → 4,46 % | baseline.json, metrics.json → test.wmape, test.wmape_perissable |
| 12 | 28 rayons sur 33 | chiffres_calcules.json → rayons_modele_meilleur, rayons_compares (evaluate_par_rayon.csv contre baseline_par_rayon.csv) |
| 13 | 1,97 M MAD ; −33,6 % | reports/metrics.json → gain_mad_test = 1 966 012, gain_pct_test = 0,3356 |
| 13 | 5,86 → 3,89 M MAD | baseline.json → test.cout_mad = 5 857 726 ; metrics.json → test.cout_mad = 3 891 714 |
| 13 | 1,05 M (marge) ; 0,92 M (modèle) | chiffres_calcules.json → gain_marge = 1 047 759, gain_modele = 918 253 (regle_ajustee_test.cout_mad = 4 809 967) |
| 13 | 12,8 M MAD par an | reports/sensibilite.json → gain_mad_an_reference = 12 779 078 |
| 13 | 11 scénarios ; ≥ 24,9 % ; ×2 | reports/sensibilite.csv (11 lignes, coûts ×0,5 et ×2) ; sensibilite.json → gain_pct_min = 0,2494 |
| 14 | 18 versions ; v18 ; champion | mlflow.db → model_versions (ventes : 18), registered_model_aliases (champion → 18) ; capture docs/captures/mlflow_registre.png |
| 15 | 16 ms ; médiane et p95 : 16,4 / 26,4 ms (1 client) ; 219,6 ms (20 clients) ; 20 clients | README.md, section latence (api/mesurer_latence.ps1 ; non stockées dans reports/) |
| 15 | 26 tests ; 200, 401, 422, 429 ; magasin fermé → 0 | pytest api/tests/test_api.py relancé le 2026-12-17 : 26 passed |
| 16 | magasin 99 ; 5 s | web/commandes/forms.py → magasin max_value = 54 (99 refusé) ; timeout=5 sur l'appel à l'API (CLAUDE.md, conventions TP11) |
| 17 | 2 pods ; v16 ; v18 ; 1 commande (rollout undo) | api/k8s/deployment.yaml (replicas, sonde /health) ; api/k8s/demo_rollout.ps1 ; v16 refusée : reports/surveillance.csv |
| 18 | 5 cycles ; 4 promotions ; 1 refus | reports/surveillance.csv → 5 lignes réelles : 4 « promu », 1 « garde » |
| 18 | 30/07 : v16 refusée ; 13/08 : règle 14,6 %, modèle 8,5 % | reports/surveillance.csv → candidat 16, cout_candidat 3 718 661 > cout_champion 3 670 896 ; wmape_regle 0,1456, wmape 0,0846 |
| 18 | + 1 % | params.yaml → surveillance.tolerance_promotion = 0,01 |
| 19 | 30/07 : 8,8 % contre 7,5 % | reports/surveillance.csv → donnees_jusqu_au 2017-07-30 : wmape 0,0880, wmape_regle 0,0751 |
| 19 | PSI 2,08 ; 13,5 % ; 3 alertes | reports/surveillance.csv → ligne « derive simulee » : psi_promo_relative 2,0755, wmape 0,135, 3 alertes |
| 19 | PSI 0,17 ; seuil 0,2 | reports/surveillance.csv → psi_promo_relative 0,1694 ; params.yaml → surveillance.seuil_psi = 0,2 |
| 20 | 16 993 ; 18 082 ; 15 996 ; magasin 44 | reports/explicabilite.json → cas (prevision 16 993,3 ; regle_4_semaines 18 081,5 ; ventes_reelles 15 996) |
| 21 | 7 groupes ; 4,71 pts (règle 4,66) | reports/explicabilite.json → equite.type_magasin (5 types) + perissable (2 groupes), groupes_ou_modele_pire_que_regle = [] ; ecart_wmape_modele, ecart_wmape_regle |
| 21 | type C 10,3 % | reports/xai/equite_type_magasin.csv → C : modèle 0,1032 |
| 22 | 6,89 % ; −33,6 % ; 4,46 % contre 6,01 % | metrics.json → test.wmape, gain_pct_test, test.wmape_perissable ; baseline.json → test.wmape_perissable |
| 22 | 7,3 % ; −10 % | params.yaml → validation |
| 22 | 881 lignes PRODUCE quasi nulles | chiffres_calcules.json → quasi_nuls_restants.lignes = 881 (toutes PRODUCE, 0,38 % de l'entraînement) |
| 22 | seuil de PSI 0,15 | README.md, section surveillance (réglage proposé, non appliqué) |
