# Notes de l'orateur — présentation v2

Générées par `scripts/make_deck.py` (identiques aux notes du fichier PowerPoint).

## Slide 1

**⏱ Durée** : 0:10

**🎯 Message clé** : Un modèle qui commande mieux que la règle actuelle, mis en service comme en entreprise.

**🗣 Ce que je dis** (80 mots) :

> Bonjour. Nous sommes Oumaima Oussi et Younes Lallaoui. Notre projet répond à une question simple d'une enseigne de supermarchés : combien commander chaque semaine, dans chaque rayon de chaque magasin. Nous avons construit un modèle de prévision, mais surtout toute la chaîne qui le met en service : versionnement, API, site, surveillance et réentraînement automatique chaque lundi. Le chiffre à retenir dès maintenant : le coût des erreurs de commande baisse d'un tiers par rapport à la règle utilisée aujourd'hui.

**📊 Comment lire la slide** : Un seul chiffre sur la slide : −33,6 %, en vert à droite. C'est le gain final, expliqué slide 13.

**💡 Interprétation** : Le gain se mesure en dirhams, pas en précision : c'est ce que demande le sujet 21. Annoncer le résultat dès le début donne un fil conducteur au jury.

**❓ Questions probables du jury** :

- *Ce −33,6 % est-il mesuré sur des données que le modèle n'a pas vues ?* → Oui : sur les 8 dernières semaines (19 juin – 13 août 2017), jamais utilisées pour l'entraînement ni les réglages.

**➡ Transition** : Voici comment ces 20 minutes sont organisées.

## Slide 2

**⏱ Durée** : 0:10

**🎯 Message clé** : Six parties, du problème métier jusqu'à la surveillance du modèle en service.

**🗣 Ce que je dis** (72 mots) :

> Notre présentation suit six parties. D'abord le problème de l'enseigne et les données. Ensuite notre démarche et la comparaison des modèles, puis les résultats et le gain en dirhams. Nous montrerons ensuite la mise en production : le registre MLflow, l'API, l'application et le déploiement. Puis la surveillance et le réentraînement automatique du lundi. Enfin, l'explication d'une prévision et la vérification de l'équité, avant de conclure et de répondre à vos questions.

**📊 Comment lire la slide** : Six blocs de gauche à droite ; les couleurs reviennent sur les slides de chaque partie.

**💡 Interprétation** : Le plan suit le chemin d'une prévision : du problème métier au modèle, puis du modèle au service surveillé. Il couvre tous les points demandés pour la soutenance.

**❓ Questions probables du jury** :

- *Où est la démonstration ?* → Dans les parties 4 et 5 : registre MLflow, API, application avec une erreur volontaire, flow Prefect et tableau de surveillance.

**➡ Transition** : Commençons par le problème de l'enseigne.

## Slide 3

**⏱ Durée** : 0:35

**🎯 Message clé** : La question : un modèle peut-il commander mieux que la règle actuelle, en dirhams ?

**🗣 Ce que je dis** (106 mots) :

> Une enseigne passe ses commandes chaque lundi, pour 54 magasins et 33 rayons. Si elle commande trop peu, le rayon est vide et la vente est perdue : nous comptons 2 dirhams par unité manquante. Si elle commande trop, les produits frais sont jetés, 3 dirhams par unité, et les produits secs sont stockés, 0,3 dirham. Aujourd'hui, elle commande la moyenne des 4 dernières semaines, qui se trompe de 8,63 %. Avant d'entraîner quoi que ce soit, nous avons fixé trois critères : une erreur inférieure ou égale à 7,3 %, un coût réduit d'au moins 10 %, et pas de dégradation sur les rayons frais.

**📊 Comment lire la slide** : À gauche, le contexte en 4 puces. À droite, les 3 cartes vertes : ce sont les critères que l'on cochera à la conclusion.

**💡 Interprétation** : Les coûts sont asymétriques : une rupture coûte 2 MAD mais un invendu sec seulement 0,3 MAD. La meilleure commande n'est donc pas la prévision moyenne, ce qui justifie plus loin la marge k. 7,3 % correspond à 15 % de mieux que la règle (8,6 % × 0,85).

**❓ Questions probables du jury** :

- *D'où viennent les coûts de 2, 3 et 0,3 MAD ?* → Ce sont des hypothèses du cadrage, dans params.yaml ; slide 13, on les divise et multiplie par 2 : le gain reste ≥ 24,9 %.
- *Pourquoi le WMAPE et pas le RMSE ou le MAPE ?* → Le WMAPE pèse chaque erreur selon le volume : un écart sur GROCERY I compte plus que sur BOOKS, comme en magasin ; le MAPE explose sur les petits rayons.

**➡ Transition** : Voyons maintenant sur quelles données nous avons travaillé.

## Slide 4

**⏱ Durée** : 0:20

**🎯 Message clé** : Des données réelles et volumineuses : 3 millions de lignes, 1 729 séries à prévoir.

**🗣 Ce que je dis** (87 mots) :

> Nos données viennent du concours Kaggle Favorita, une chaîne de supermarchés en Équateur. Le fichier principal contient 3 millions de lignes : les ventes de chaque rayon, dans chaque magasin, chaque jour, avec le nombre d'articles en promotion. Trois fichiers complètent le contexte : les magasins, les jours fériés et le prix du pétrole. Nous n'utilisons pas les transactions, car le nombre de tickets n'est pas connu au moment de passer la commande. Après regroupement par semaine, il reste 1 729 séries à prévoir, sur 175 semaines.

**📊 Comment lire la slide** : Le tableau se lit ligne par ligne : fichier, rôle, volume. Pointer train.csv (3 millions) puis les 3 chiffres verts en bas.

**💡 Interprétation** : Refuser transactions.csv est un choix anti-fuite : une variable inconnue le lundi matin donnerait un excellent score en test mais serait inutilisable en production. Il y a 1 729 séries et non 54 × 33 = 1 782, car certains magasins n'ont pas tous les rayons.

**❓ Questions probables du jury** :

- *Pourquoi travailler à la semaine et pas au jour ?* → Les commandes sont hebdomadaires : prévoir le jour ajouterait du bruit sans servir la décision.
- *Où sont versionnées les données ?* → Dans DVC (data/raw.dvc), avec un remote local C:\dvcstore-ventes et le tag Git v1-donnees.

**➡ Transition** : Que racontent ces données ?

## Slide 5

**⏱ Durée** : 0:25

**🎯 Message clé** : La demande croît et elle est saisonnière : une moyenne mobile arrive toujours en retard.

**🗣 Ce que je dis** (92 mots) :

> Ce graphique montre les ventes totales chaque semaine, sur un périmètre constant de 47 magasins et 17 rayons enregistrés sans interruption. Deux choses se voient. Les ventes montent : 24 % de plus en fin de période qu'au début. Et chaque décembre, il y a un pic net. Par ailleurs, trois rayons, GROCERY I, BEVERAGES et PRODUCE, font 65 % des unités vendues : c'est là que se joue l'essentiel du coût. Une règle qui recopie la moyenne des 4 dernières semaines est donc toujours en retard sur une demande qui monte.

**📊 Comment lire la slide** : Axe horizontal : les semaines de 2014 à 2017 ; vertical : millions d'unités. Les zones bleue et orange à droite sont la validation et le test.

**💡 Interprétation** : La croissance explique deux choix : la règle sous-commande, et un modèle à arbres sur les ventes brutes ne sait pas prédire au-delà des valeurs vues. D'où notre cible en ratio (slide 11). Sur toutes les séries, le total brut afficherait environ +90 %, faussé par des mois non enregistrés (PRODUCE, BEVERAGES).

**❓ Questions probables du jury** :

- *Pourquoi ce périmètre de 47 magasins ?* → Ce sont les magasins déjà ouverts la première semaine ; les 7 autres apparaissent plus tard : les compter ferait passer des ouvertures pour de la croissance.
- *Et l'effet des promotions ?* → Avec 3 fois plus d'articles en promo que d'habitude, un rayon vend 4 % au-dessus de sa moyenne récente (médiane) ; la promo relative est la 6e variable de SHAP.

**➡ Transition** : Ces données cachent aussi des pièges.

## Slide 6

**⏱ Durée** : 0:35

**🎯 Message clé** : Les fermetures et les rayons non enregistrés sont retirés explicitement, car un zéro n'y est pas une demande.

**🗣 Ce que je dis** (100 mots) :

> Le sujet nous prévenait : les fermetures et les promotions faussent tout. Voici le magasin 18 : il vend zéro pendant 110 jours, d'août à décembre 2016. Il était fermé. Si on gardait ces zéros, le modèle croirait que personne n'achète et apprendrait à sous-commander. Sur toute la période, nous retirons 3 869 jours de magasins fermés, et le nombre de jours ouverts devient une variable. De même, un rayon à zéro pendant au moins 56 jours n'est pas tenu : 248 843 lignes retirées. Enfin, la promotion n'est pas enregistrée avant avril 2014 : nous démarrons au 7 avril.

**📊 Comment lire la slide** : Ventes du magasin 18 par jour ; la zone rouge est la fermeture. Les deux autres traitements sont écrits dans les encadrés.

**💡 Interprétation** : Limite à assumer : la règle des 56 jours ne retire pas tout. Pendant des trous d'enregistrement de PRODUCE, certains magasins gardent des valeurs quasi nulles mais non nulles : 881 lignes, 0,38 % de l'entraînement, toutes en 2014-2015. Le test (2017) n'est pas touché.

**❓ Questions probables du jury** :

- *Pourquoi 56 jours ?* → Au-delà de 8 semaines à zéro, ce n'est plus un creux de demande ; à 28 ou 90 jours, on retirerait 274 994 ou 237 093 lignes : la conclusion ne change pas.
- *Et les jours fériés ?* → Traités par type : Local = ville, Regional = province, National = tout le pays ; jour transféré = jour travaillé ; plus le séisme d'avril 2016.

**➡ Transition** : Une fois les données propres, comment mesurer une erreur ?

## Slide 7

**⏱ Durée** : 0:45

**🎯 Message clé** : Le WMAPE mesure l'erreur en unités, le coût en MAD mesure ce qu'elle coûte : on décide sur le coût.

**🗣 Ce que je dis** (106 mots) :

> Nous découpons le temps : le modèle apprend jusqu'au 23 avril 2017, nous réglons sur les 8 semaines suivantes, et nous notons sur les 8 dernières, qu'il n'a jamais vues. Deux mesures. Le WMAPE : la somme des erreurs en unités, divisée par les ventes. Puis le coût : chaque unité manquante coûte 2 dirhams, chaque invendu 3 dirhams pour le frais. Exemple réel : DAIRY au magasin 44, la semaine du 7 août, 15 996 pots vendus. La règle en commandait 18 082 : 2 086 jetés, 6 256 dirhams. Le modèle en prévoyait 16 993 : 997 en trop, 2 992 dirhams. Moitié moins.

**📊 Comment lire la slide** : À gauche la frise du découpage, puis les deux formules. À droite, l'exemple : comparer les deux montants en couleur.

**💡 Interprétation** : Un découpage aléatoire mélangerait passé et futur : le modèle verrait la semaine suivante via les lags, c'est une fuite. Ici, toutes les variables sont connues le lundi matin (lags d'au moins 1 semaine). L'exemple montre que le gain en MAD dépend du type de rayon : sur le frais, chaque unité en trop coûte 10 fois plus que sur le sec.

**❓ Questions probables du jury** :

- *Pourquoi ne pas faire de validation croisée ?* → Sur une série temporelle, une validation croisée classique mélange le futur et le passé ; nous gardons un découpage temporel strict, imposé aussi à H2O (nfolds = 0).
- *Le WMAPE de 6,89 % est-il le même en validation ?* → Non : 8,35 % en validation contre 9,69 % pour la règle ; les deux périodes montrent le même écart en faveur du modèle.

**➡ Transition** : Voici la chaîne d'outils qui produit et sert ces prévisions.

## Slide 8

**⏱ Durée** : 0:25

**🎯 Message clé** : Chaque exigence du sujet est tenue par un outil vu en TP, et la boucle du lundi relie tout.

**🗣 Ce que je dis** (88 mots) :

> Voici la chaîne complète. En haut, le chemin d'une prévision : les données versionnées par DVC, l'entraînement tracé dans MLflow, la comparaison avec deux AutoML, le registre où l'alias champion désigne le modèle en service, puis l'API dans Docker, appelée par le site Django et l'application Flutter. En bas, la boucle : chaque lundi à 6 heures, Prefect lance le flow, qui surveille le champion, alerte Node-RED si besoin, réentraîne, et ne promeut un nouveau modèle que s'il coûte moins cher. Chaque brique vient d'un TP du module.

**📊 Comment lire la slide** : Lire le haut de gauche à droite, puis la boucle du bas. La flèche orange montre que le flow met à jour le registre.

**💡 Interprétation** : Le code des TP a été copié puis adapté (en-tête « adapte de … (TPn) » dans chaque fichier) : c'est la méthode demandée. La boucle ferme la chaîne : sans elle, le modèle vieillirait sans que personne ne le voie.

**❓ Questions probables du jury** :

- *Pourquoi Prefect plutôt qu'un simple planificateur Windows ?* → Prefect garde l'historique de chaque exécution, réessaie en cas d'échec et s'affiche sur le port 4200 : c'est l'outil du TP7.
- *Que se passe-t-il si Node-RED est arrêté ?* → Le flow continue ; l'alerte est aussi écrite dans le journal de surveillance (reports/surveillance.csv).

**➡ Transition** : Entrons dans la partie entraînement, avec une démonstration.

## Slide 9

**⏱ Durée** : 1:00

**🎯 Message clé** : Le pipeline est rejouable et chaque entraînement est tracé.

**🗣 Ce que je dis** (90 mots) :

> Démonstration. En haut, les six étapes du pipeline DVC. Je lance dvc repro : DVC compare les empreintes du code, des données et des paramètres. Rien n'a changé, donc il saute les étapes et reprend ses résultats en cache, en quelques secondes. Dans MLflow, voici nos 30 entraînements, deux fois plus que les 15 demandés : variantes de cible, de perte, d'hyperparamètres, plus FLAML et H2O. Je coche les meilleurs et je compare leur erreur et leur coût. Comme tous sont évalués par le même code, la comparaison est honnête.

**📊 Comment lire la slide** : Chevrons : gris = préparation et règle actuelle, vert = modèle. Dessous, les trois chiffres clés ; en démonstration, on montre MLflow en direct.

**💡 Interprétation** : Le cache DVC n'est pas qu'un gain de temps : au dernier cycle du lundi, les entrées étaient identiques à celles de la v7 ; DVC a restauré le même modèle au lieu de le réentraîner. La v18 en service est donc exactement la v7.

**❓ Questions probables du jury** :

- *Que contient un run MLflow ?* → Les paramètres (params.yaml), les métriques de validation et de test, le modèle, et des fichiers comme MODEL_CARD.md.
- *Pourquoi DVC et pas seulement Git ?* → Git ne versionne pas 116 Mo de données ; DVC garde leur empreinte dans Git et les fichiers dans le remote C:\dvcstore-ventes.

**➡ Transition** : Parmi ces runs, quelles approches avons-nous comparées ?

## Slide 10

**⏱ Durée** : 0:35

**🎯 Message clé** : La façon de poser le problème compte plus que la recherche automatique : seul notre LightGBM passe l'objectif.

**🗣 Ce que je dis** (91 mots) :

> Nous avons comparé quatre approches sur les mêmes 8 semaines de test. La règle actuelle se trompe de 8,63 %. FLAML, qui a essayé 30 LightGBM, fait 8,95 % : pire que la règle. H2O, dont le meilleur modèle est une forêt aléatoire, fait 7,75 % : mieux que la règle, mais au-dessus de l'objectif de 7,3 %. Notre LightGBM fait 6,89 %, sous l'objectif. C'est aussi le moins cher : 3,89 millions de dirhams de coût, contre 4,39 pour H2O et 4,94 pour FLAML. Les deux AutoML sont donc refusés.

**📊 Comment lire la slide** : Une barre par approche ; la ligne pointillée est l'objectif de 7,3 %. Seule la barre verte passe dessous.

**💡 Interprétation** : FLAML et H2O apprennent les ventes brutes. Or les ventes croissent ; un arbre ne prédit jamais au-delà des valeurs vues à l'entraînement, d'où la sous-prévision de FLAML (biais −2,08 %). H2O moyenne beaucoup d'arbres : presque sans biais (−0,10 %) mais moins précis. FLAML échoue aussi sur les rayons frais.

**❓ Questions probables du jury** :

- *Pourquoi ne pas avoir donné la cible en ratio aux AutoML ?* → Pour comparer avec leur usage standard du TP6 ; c'est noté comme piste dans reports/comparaison_automl.md.
- *H2O coûte moins que la règle : pourquoi le refuser ?* → Il ne passe pas l'objectif (7,75 %) et il dépend de Java et d'un serveur qui perd ses modèles au redémarrage.

**➡ Transition** : Regardons comment notre modèle transforme une prévision en commande.

## Slide 11

**⏱ Durée** : 0:30

**🎯 Message clé** : Le modèle prévoit, la marge k transforme la prévision en commande la moins coûteuse.

**🗣 Ce que je dis** (104 mots) :

> Notre modèle est un LightGBM à 30 variables. Au lieu de prédire des unités, de 1 à plus de 200 000 par semaine, il prédit un ratio : les ventes divisées par la moyenne des 4 dernières semaines. Ce ratio tourne autour de 1, un seul modèle sert donc tous les rayons et suit la croissance. Ensuite, la commande n'est pas la prévision. Sur la validation, nous avons cherché la marge qui coûte le moins : 0 % pour les produits frais, 17 % pour les autres. Ce graphique montre le coût selon la marge : le point bas de chaque courbe donne k.

**📊 Comment lire la slide** : Axe horizontal : la marge ajoutée à la prévision ; vertical : le coût sur la validation. Courbe verte = frais, orange = sec ; les points marquent le minimum.

**💡 Interprétation** : C'est la logique du « vendeur de journaux » : on commande au quantile 2 ÷ (2 + coût de l'invendu). Pour le sec, 2 ÷ 2,3 = 87 % : viser haut, d'où +17 %. Pour le frais, 2 ÷ 5 = 40 % : viser à peine sous la médiane, d'où k = 0. Le biais de −2 % du modèle est ainsi compensé là où c'est rentable.

**❓ Questions probables du jury** :

- *Pourquoi LightGBM ?* → Rapide (1 200 arbres en quelques minutes), il gère les catégories (magasin, rayon) et les valeurs manquantes.
- *Quelles sont les 30 variables ?* → Ventes passées et moyennes (9), promotions (4), calendrier (9), contexte (8 : magasin, rayon, type, ville, région, cluster, frais, pétrole) ; toutes connues le lundi matin.

**➡ Transition** : Avec ces choix, quels résultats sur le test ?

## Slide 12

**⏱ Durée** : 0:35

**🎯 Message clé** : Le gain est large et touche surtout les produits frais, qui coûtent le plus cher en invendus.

**🗣 Ce que je dis** (89 mots) :

> Sur le test, l'erreur passe de 8,63 à 6,89 % : 20 % de mieux. Sur les rayons frais, elle passe de 6,01 à 4,46 %, 26 % de mieux : c'était notre troisième critère. Sur les autres rayons, de 9,93 à 8,09 %. Rayon par rayon, le modèle fait mieux que la règle dans 28 rayons sur 33. Les cinq où il perd sont de petits rayons : BOOKS n'a vendu que 67 livres en 8 semaines, une erreur de quelques unités y fait des centaines de points.

**📊 Comment lire la slide** : Pour chaque groupe, barre grise = règle des 4 semaines, barre verte = modèle ; plus bas, c'est mieux.

**💡 Interprétation** : Pourquoi mieux sur le frais : séries volumineuses et régulières, où la moyenne de 4 semaines réagit en retard aux promotions et aux fériés, alors que le modèle les voit venir. Le modèle sous-prévoit de 2 % (biais −2,0 %, règle +1,5 %), mais la marge k le compense dans la commande.

**❓ Questions probables du jury** :

- *Le modèle est pire sur 5 rayons : est-ce grave ?* → Ils pèsent très peu : LADIESWEAR, le plus gros, vend 34 255 unités en 8 semaines, contre 13,9 millions pour GROCERY I.
- *Un biais négatif, n'est-ce pas des ruptures ?* → Sur la prévision oui, mais la commande ajoute +17 % sur le sec : le biais de la commande devient +9 %, au bon niveau pour le coût.

**➡ Transition** : Et en dirhams, combien cela rapporte-t-il ?

## Slide 13

**⏱ Durée** : 0:35

**🎯 Message clé** : Le gain est réel et robuste : 1,97 M MAD en 8 semaines, quels que soient les coûts supposés.

**🗣 Ce que je dis** (91 mots) :

> Voici la réponse au sujet, en dirhams. Avec la règle actuelle, les erreurs de commande coûtent 5,86 millions sur 8 semaines. Si l'on ajoute seulement une marge à la règle, on descend à 4,81 millions. Avec notre modèle et sa marge, 3,89 millions. Gain total : 1,97 million, un tiers du coût, soit environ 12,8 millions par an. Comme nos coûts unitaires sont des hypothèses, nous les avons divisés et multipliés par deux, un par un puis ensemble : dans les 11 scénarios, le gain reste entre 25 et 51 %.

**📊 Comment lire la slide** : Trois barres : la règle, la règle avec une marge, le modèle avec sa marge. Les montants en couleur sont les deux marches.

**💡 Interprétation** : Séparer la marge du modèle est une question d'honnêteté : une partie du gain viendrait d'une simple règle de commande, sans IA. Le modèle apporte 0,92 M de plus, soit 19 % de mieux que la règle ajustée. Le pire scénario (24,9 %) est celui où l'invendu sec coûte deux fois plus.

**❓ Questions probables du jury** :

- *12,8 M par an, comment le calculez-vous ?* → 1 966 012 MAD ÷ 8 semaines × 52 : une extrapolation qui suppose une année semblable à l'été 2017.
- *Le gain tient-il si l'enseigne a d'autres coûts ?* → Oui dans les 11 scénarios ; dans le pire, 24,9 %, et le modèle bat encore la règle ajustée de 18,9 %.

**➡ Transition** : Passons à la mise en production, en commençant par le registre MLflow.

## Slide 14

**⏱ Durée** : 0:40

**🎯 Message clé** : Le registre sépare l'entraînement du service : l'alias champion dit quel modèle l'API utilise.

**🗣 Ce que je dis** (84 mots) :

> Voici le registre de MLflow. Notre modèle s'appelle ventes ; il a 18 versions, une par entraînement retenu, et l'alias champion pointe sur la version 18. Les deux AutoML, FLAML et H2O, sont enregistrés à part, pour garder la trace de la comparaison. L'API ne connaît pas de numéro de version : au démarrage, elle charge ventes arobase champion. Promouvoir un nouveau modèle, c'est déplacer cet alias. Revenir en arrière, c'est le remettre sur la version précédente, sans reconstruire l'image ni modifier le code.

**📊 Comment lire la slide** : Première ligne : le modèle ventes, sa dernière version (18) et l'alias champion. Les deux lignes suivantes : les AutoML.

**💡 Interprétation** : Le flow du lundi utilise exactement ce mécanisme : il enregistre chaque candidat comme nouvelle version, et ne déplace l'alias que si le candidat coûte moins cher. Une version refusée, comme la v16, reste dans le registre pour l'audit.

**❓ Questions probables du jury** :

- *Comment revenir en arrière ?* → Remettre l'alias champion sur la version précédente (TP3), puis redémarrer l'API ; ou « kubectl rollout undo » côté déploiement.
- *Pourquoi un alias plutôt qu'un numéro ?* → Le code reste identique d'une version à l'autre ; seul le registre change, et il garde l'historique.

**➡ Transition** : Ce modèle est servi par une API.

## Slide 15

**⏱ Durée** : 0:45

**🎯 Message clé** : L'API suit les six étapes et la sécurité du TP10, et elle est testée automatiquement.

**🗣 Ce que je dis** (87 mots) :

> Le modèle est servi par une API FastAPI. Elle charge le champion une seule fois au démarrage. Chaque demande est vérifiée : sans la bonne clé, code 401 ; un magasin 99 ou une promotion négative, code 422 ; trop de demandes par minute, code 429. Les échanges passent en HTTPS et le conteneur tourne sans droits administrateur. Chaque prévision est journalisée avec son identifiant, sa version et sa durée, jamais les données saisies. Elle répond en 16 millisecondes, et 26 tests automatiques vérifient tous ces cas.

**📊 Comment lire la slide** : Barres de latence en millisecondes : médiane et p95, pour 1 client puis 20 clients simultanés.

**💡 Interprétation** : Avec 20 clients, la médiane monte à 220 ms : ce n'est pas le calcul (15 à 20 ms) mais l'attente, car le débit plafonne vers 92 requêtes par seconde. Passer à 2 processus n'a rien changé sur cette machine.

**❓ Questions probables du jury** :

- *Où est stockée la clé d'API ?* → Dans .env, jamais versionné ; Docker la reçoit par --env-file, kind par un Secret.
- *Pourquoi ne pas journaliser les entrées ?* → Pour ne garder aucune donnée métier dans les journaux ; l'id_requete suffit à retrouver une demande.

**➡ Transition** : Voyons comment le chef de rayon utilise cette API.

## Slide 16

**⏱ Durée** : 1:30

**🎯 Message clé** : L'interface est simple, refuse les erreurs et reste utile quand l'API est en panne.

**🗣 Ce que je dis** (93 mots) :

> Démonstration sur le site Django, celui du chef de rayon. Magasin 44, rayon DAIRY, semaine du 14 août, promotion 0 : le site conseille environ 11 000 unités, affiche la règle des 4 semaines à côté et la version du modèle. Si je laisse la promotion vide, l'API reprend celle de la semaine passée et la commande monte à 18 600. Maintenant, une erreur volontaire : magasin 99, le formulaire refuse sans appeler l'API. Puis j'arrête l'API : après 5 secondes, le site l'annonce et affiche la dernière commande connue, avec sa date.

**📊 Comment lire la slide** : Trois cartes, dans l'ordre de la démonstration : cas normal, erreur de saisie, panne de l'API.

**💡 Interprétation** : L'effet de la promo est visible en direct : de 11 087 à 18 600 pour DAIRY, ce que confirme SHAP (la promo est la 6e contribution du cas). Copier la référence puis chercher dans « docker logs ventes-api » prouve la traçabilité de bout en bout. L'application mobile Flutter (option) affiche la même prévision.

**❓ Questions probables du jury** :

- *Pourquoi la promo vide donne 180 ?* → Vide veut dire « même promotion que la semaine passée » ; 180 est le nombre d'articles en promotion du rayon sur 7 jours.
- *Le navigateur connaît-il la clé d'API ?* → Non : le site Django appelle l'API côté serveur, la clé reste dans .env.

**➡ Transition** : Côté déploiement, que se passe-t-il si une mauvaise version part en production ?

## Slide 17

**⏱ Durée** : 0:45

**🎯 Message clé** : Le retour arrière est démontré au niveau du déploiement, sans coupure de service.

**🗣 Ce que je dis** (84 mots) :

> L'API est construite en image Docker, ordonnée pour le cache : les dépendances d'abord, le code ensuite, donc une modification du code se reconstruit en quelques secondes. Elle tourne sans droits administrateur. Sur un cluster Kubernetes local, kind, deux copies de l'API servent la version 18. Je déploie volontairement la version 16, celle que le flow a refusée : l'API répond version 16. Une commande, rollout undo, et l'on revient à la 18. Un client interroge l'API chaque seconde pendant toute l'opération, sans erreur.

**📊 Comment lire la slide** : Les 4 étapes en haut, l'erreur volontaire en rouge ; dessous, les chiffres clés de la démonstration.

**💡 Interprétation** : Deux niveaux de retour arrière existent : l'alias dans MLflow (le modèle) et rollout undo (le déploiement). Avec une sonde /health, Kubernetes n'envoie du trafic qu'aux pods prêts.

**❓ Questions probables du jury** :

- *Pourquoi kind et pas un vrai cluster ?* → C'est l'outil du TP9 ; les mêmes fichiers YAML fonctionneraient sur un cluster managé.
- *Comment savez-vous quelle version tourne ?* → La route /v1/model-info renvoie la version ; elle est aussi dans chaque réponse de prévision.

**➡ Transition** : Le modèle en service vieillit : comment le réentraîner ?

## Slide 18

**⏱ Durée** : 1:00

**🎯 Message clé** : Le réentraînement hebdomadaire est automatisé et démontré : chaque lundi, le flow décide seul.

**🗣 Ce que je dis** (98 mots) :

> Chaque lundi à 6 heures, Prefect lance notre flow. Nos données s'arrêtant en août 2017, nous avons rejoué 5 lundis en livrant une semaine de plus à chaque fois. Le flow mesure l'erreur du champion sur la semaine reçue, réentraîne avec dvc repro, puis compare le coût du candidat à celui du champion. Quatre fois, le candidat est moins cher : il est promu. Le 30 juillet, la version 16 coûte plus cher que la 15 en service : elle est refusée. Le flow a aussi tourné tout seul, un vrai lundi, le 14 décembre à 6 heures.

**📊 Comment lire la slide** : Courbe verte : erreur du modèle en service chaque semaine ; grise : la règle. Sous chaque point, la décision du flow.

**💡 Interprétation** : Le 30 juillet est la seule semaine où le modèle fait pire que la règle : c'est aussi celle de l'alerte (slide suivante). Le 13 août, la règle s'effondre à 14,6 % alors que le modèle reste à 8,5 % : c'est la semaine où il rapporte le plus.

**❓ Questions probables du jury** :

- *Pourquoi simuler les lundis ?* → Les données Kaggle s'arrêtent le 15 août 2017 ; chaque cycle livre une semaine réelle de plus, comme un lundi de production.
- *Que fait le flow si le candidat est pire ?* → Il garde le champion, enregistre le candidat sans alias et note la décision dans le journal de surveillance.

**➡ Transition** : Comment avons-nous détecté la mauvaise semaine du 30 juillet ?

## Slide 19

**⏱ Durée** : 1:00

**🎯 Message clé** : La surveillance combine dérive des données (PSI) et performance (erreur) ; le 30 juillet, c'est la performance qui a alerté.

**🗣 Ce que je dis** (98 mots) :

> Voici le tableau de surveillance, servi par l'API : une ligne par lundi, les alertes en rouge. Chaque lundi, deux questions. Les données changent-elles ? Le PSI compare la répartition d'une variable à celle de l'année passée ; au-dessus de 0,2, c'est une dérive. Le modèle se trompe-t-il plus ? Au-delà de 10 % d'erreur, ou s'il fait pire que la règle, on alerte. Le 30 juillet, l'erreur est de 8,8 % contre 7,5 % pour la règle : alerte envoyée à Node-RED. Enfin, nous simulons une dérive : PSI à 2,08, erreur à 13,5 %, trois alertes.

**📊 Comment lire la slide** : Une ligne par cycle, la plus récente en haut ; colonnes : erreur du modèle et de la règle, coûts, PSI maximal, alertes, décision.

**💡 Interprétation** : Le 30 juillet, un plan promotionnel inhabituel : le PSI de la promo relative monte à 0,17, zone « à surveiller » mais sous 0,2, et le modèle sous-prévoit (biais −6,6 %). Avec un seuil à 0,15, la dérive aurait été vue en même temps : réglage à discuter avec le métier.

**❓ Questions probables du jury** :

- *Que fait-on après une alerte ?* → Le flow a déjà réentraîné ; si le candidat est meilleur il est promu, sinon on garde le champion et on analyse la variable en dérive.
- *Pourquoi le PSI sur la promo relative ?* → C'est la variable la plus instable : elle dépend des plans promotionnels, décidés par l'enseigne chaque semaine.

**➡ Transition** : Reste la question du chef de rayon : pourquoi ce chiffre-là ?

## Slide 20

**⏱ Durée** : 0:50

**🎯 Message clé** : Chaque prévision s'explique variable par variable, et l'explication est stable.

**🗣 Ce que je dis** (103 mots) :

> Le chef de rayon peut demander pourquoi le modèle conseille 16 993 pots au lieu des 18 082 de la règle. SHAP répond, variable par variable. Le niveau élevé de la moyenne des 4 semaines tire la prévision vers le bas, comme la semaine S-4 ; les ventes de la semaine passée et celles de l'an dernier tirent vers le haut ; la promotion ajoute un peu. Au total, le modèle prévoit 6 % sous la moyenne, et la vente réelle, 15 996, lui donne raison. LIME, une seconde méthode, trouve la même variable principale. Tout est résumé dans MODEL_CARD.md, journalisée dans MLflow.

**📊 Comment lire la slide** : Barres rouges : poussent la prévision vers le haut ; bleues : vers le bas. Les valeurs sont en log du ratio.

**💡 Interprétation** : En importance globale, les ventes de la semaine passée sont la première variable (26 % de l'importance SHAP). Aucune ne dépasse 60 % du gain (la première pèse 22,7 %) : le modèle ne repose pas sur une seule information. LIME donne la même règle principale sur 5 graines : l'explication n'est pas due au hasard.

**❓ Questions probables du jury** :

- *Quelle différence entre SHAP et LIME ?* → SHAP répartit exactement la prévision entre les variables ; LIME approche le modèle autour d'un cas par un modèle simple.
- *Que contient la fiche modèle ?* → Usage prévu, données, algorithme, scores, limites et équité : MODEL_CARD.md, dans l'expérience MLflow « explicabilite ».

**➡ Transition** : Le modèle est-il aussi bon pour tous les magasins ?

## Slide 21

**⏱ Durée** : 0:30

**🎯 Message clé** : Le modèle ne sacrifie aucun groupe : il bat la règle partout, sans creuser les écarts.

**🗣 Ce que je dis** (77 mots) :

> Nous avons vérifié l'équité avec Fairlearn, en calculant l'erreur par groupe : les cinq types de magasins, de A à E, et les rayons frais ou secs. Le modèle fait mieux que la règle dans les sept groupes. L'écart entre le meilleur et le pire type de magasin est de 4,71 points pour le modèle, contre 4,66 pour la règle : pratiquement le même. Entre frais et sec, il se réduit même, de 3,92 à 3,62 points.

**📊 Comment lire la slide** : Pour chaque groupe, barre grise = règle, barre verte = modèle, avec sa valeur au-dessus.

**💡 Interprétation** : Ici l'équité concerne des magasins, pas des personnes : un modèle bon pour les grands magasins et mauvais pour les petits pénaliserait certaines zones. Les magasins de type C restent les plus difficiles : leurs ventes sont plus irrégulières.

**❓ Questions probables du jury** :

- *L'écart entre types augmente légèrement : est-ce un problème ?* → +0,05 point seulement, et le modèle reste meilleur que la règle dans chaque type.
- *Pourquoi pas de revue humaine ?* → Le modèle ne décide rien sur des personnes, et le chef de rayon garde la main : le site conseille, il commande.

**➡ Transition** : Pour conclure, revenons à notre question.

## Slide 22

**⏱ Durée** : 0:30 (puis 4:00 de questions)

**🎯 Message clé** : La réponse à la problématique est oui, chiffrée, et la chaîne MLOps la rend durable.

**🗣 Ce que je dis** (90 mots) :

> Pour conclure : oui, un modèle commande mieux que la moyenne des 4 semaines. Les trois critères fixés au départ sont atteints : 6,89 % d'erreur, un tiers de coût en moins, et un net progrès sur les rayons frais. Mais surtout, ce modèle est versionné, servi, testé, surveillé et réentraîné chaque lundi. Nos limites : les coûts en dirhams sont des hypothèses à valider avec l'enseigne, nous prévoyons par rayon et non par produit, et quelques semaines mal enregistrées restent dans l'entraînement. Merci, nous sommes prêts pour vos questions.

**📊 Comment lire la slide** : Les trois cartes répondent aux trois critères de la slide 3 ; dessous, les limites à gauche et les perspectives à droite.

**💡 Interprétation** : La perspective la plus utile est la boucle métier : l'historique des commandes conseillées du site Django permettra de mesurer le gain réel, et non simulé. Le passage au produit demanderait des données que Kaggle ne fournit pas (le détail par article et son prix).

**❓ Questions probables du jury** :

- *Comment le chef de rayon sait-il quels produits commander ?* → Le modèle donne le volume du rayon ; la répartition entre produits reste celle qu'il fait aujourd'hui. Passer au produit est la perspective principale.
- *Avez-vous utilisé une IA ?* → Oui, un assistant de code, déclaré dans le README avec les étapes concernées ; chaque chiffre a été vérifié par une mesure.
- *Le projet respecte-t-il la loi 09-08 ?* → Aucune donnée personnelle : des ventes agrégées par magasin et par rayon ; les journaux de l'API ne gardent pas les entrées.

**➡ Transition** : (Questions du jury. Détails utiles : 30 variables (src/variables.py), 30 runs MLflow, 49 tests automatiques.)
