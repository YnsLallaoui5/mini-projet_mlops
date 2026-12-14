# Mise en ligne de l'API (bonus)

Le sujet accorde deux points de bonus à *« un projet mis en production sur un service accessible en ligne
pendant toute la durée de la soutenance, avec un tableau de bord de surveillance à jour »*.

**Solution retenue** : l'API tourne dans Docker sur le poste, et un **tunnel Cloudflare** lui donne une adresse publique en HTTPS (`https://….trycloudflare.com`). Ce mode ne demande ni compte ni carte bancaire, et une seule commande le lance : `api/en_ligne.ps1`.

Les sections 3 et 6 expliquent pourquoi ce n'est pas un hébergeur. En bref, ceux qui étaient gratuits demandent désormais une carte ou un abonnement.

## 1. Ce qui est en ligne

- **L'API FastAPI** : la même image Docker que pour la démonstration kind (`ventes-api:v18`, utilisateur non root), dans un conteneur **à part**, `ventes-api-public`.
- **Le tableau de bord de surveillance** `/tableau-de-bord` : une page publique, sans clé, avec une ligne par cycle du flow hebdomadaire. Elle montre :
  - la WMAPE du modèle et celle de la règle des 4 semaines ;
  - le biais ;
  - le coût en MAD ;
  - le PSI maximal ;
  - les alertes envoyées à Node-RED ;
  - la décision de promotion.
- **La documentation interactive** `/docs`. Les routes `/v1/...` demandent la clé `X-API-Key`.

Le tableau de bord ne contient que des chiffres agrégés, et aucune donnée personnelle (voir *Conformité à la loi 09-08* dans [MODEL_CARD.md](../MODEL_CARD.md)). Il est « à jour » au sens du sujet pour deux raisons :

- `api/exporter_modele.py` copie `reports/surveillance.csv` à côté du modèle ;
- le flow hebdomadaire appelle cet export à chaque promotion.

## 2. Sécurité du service en ligne

| Mesure | Comment |
|---|---|
| Clé propre à la mise en ligne | Elle est lue dans `api/.env.public`, qui est créé sur le poste et n'est jamais versionné (`.gitignore` : `.env.*`). La clé du poste (`api/.env`) est refusée en ligne (401, vérifié). |
| Port non exposé sur le réseau | Le conteneur public n'écoute que sur `127.0.0.1:8003`. Seul le tunnel y accède. |
| HTTPS | Cloudflare fournit le certificat public. L'image tourne en `TLS=0` derrière lui (`--proxy-headers`). |
| Comme en local | Limite de débit (60 requêtes par minute et par clé, 429), schémas bornés (422), erreurs discrètes, journal sans les données d'entrée. |

## 3. Pourquoi un tunnel, et pas un hébergeur

| Hébergeur | Ce qui a été essayé | Résultat |
|---|---|---|
| **Render**, offre gratuite | Image poussée sur GitHub Container Registry (`ghcr.io/oussioumaima7-star/ventes-api:v18`, privée), compte créé, offre *Free* choisie | Une **carte bancaire** est demandée pour vérifier le compte, même avec *Free*. Le support de Render le confirme sur son forum. On s'est arrêté là. |
| Hugging Face Spaces | Recherche seulement | Les Spaces Docker exigent l'abonnement PRO (9 $ par mois) depuis l'été 2026. |
| Koyeb, Fly.io, Google Cloud Run | Recherche seulement | Carte bancaire demandée. |

Le dépôt garde de quoi passer sur Render si une carte devient disponible :

- `render.yaml` (blueprint) ;
- `api/publier_image.ps1`, qui a servi à pousser l'image.

## 4. Mesures (2026-12-14)

| Mesure | Valeur |
|---|---|
| Mémoire du conteneur (150 requêtes, dont `/v1/predict_magasin` à 5 clients) | 261 Mio |
| Lancement de `en_ligne.ps1` | 2 min 35 au total, dont environ 1 min 30 pour que le DNS connaisse la nouvelle adresse |
| Latence par l'adresse publique (30 requêtes `/v1/predict`, 1 client) | médiane **489 ms**, p95 1 050 ms (contre ~155 ms sur le poste : l'aller-retour passe par le point de présence Cloudflare de Madrid) |
| Contrôles depuis l'adresse publique | `/health` 200 (modèle chargé) ; `/tableau-de-bord` 200 ; sans clé 401 ; clé du poste 401 ; magasin 99 → 422 ; DAIRY au magasin 44 → 18 600,4 unités (règle : 17 623,2), et l'`id_requete` se retrouve dans `docker logs ventes-api-public` |

## 5. Procédure (PowerShell, depuis `api/`)

À faire une seule fois :

```powershell
winget install --id Cloudflare.cloudflared -e     # l'outil du tunnel (deja installe sur ce poste)
```

Il faut aussi `api/.env.public`, qui est déjà créé sur ce poste. Sur un autre poste, le recréer avec une clé neuve :

```powershell
$cle = python -c "import secrets; print(secrets.token_urlsafe(32))"
"API_KEY=$cle`nLIMITE_PAR_MINUTE=60`nORIGINES_WEB=http://localhost:8082" | Set-Content .env.public -Encoding ascii
```

Le jour de la soutenance, **15 minutes avant** :

```powershell
.\en_ligne.ps1            # affiche "EN LIGNE : https://....trycloudflare.com" et ouvre le tableau de bord
```

Le script fait trois choses :

1. il lance le conteneur public avec l'image du champion exporté ;
2. il ouvre le tunnel ;
3. il attend que l'adresse réponde, puis il l'affiche.

**L'adresse change à chaque lancement** : la noter et la donner au jury à ce moment-là.

Après la soutenance :

```powershell
.\en_ligne.ps1 -Arreter   # arrete le tunnel et le conteneur public
```

Pour faire une prévision en ligne, avec la clé de `.env.public` :

```powershell
$u = "https://....trycloudflare.com"
$cle = (Select-String .env.public -Pattern '^API_KEY=(.*)$').Matches[0].Groups[1].Value
$corps = '{"magasin":44,"rayon":"DAIRY","semaine":"2017-08-14","jours_ouverts":7}'
Invoke-RestMethod -Method Post "$u/v1/predict" -Headers @{ "X-API-Key" = $cle } -ContentType "application/json" -Body $corps
```

L'application Flutter peut aussi appeler l'adresse publique, car CORS autorise `http://localhost:8082` :

```powershell
.\lancer_web.ps1 -Url $u -Cle $cle      # depuis mobile/app_ventes
```

## 6. Limites, à dire au jury

- **Ce n'est pas un hébergement** : le service vit tant que le PC est allumé, connecté, et que le tunnel tourne. Cela suffit pour « accessible en ligne pendant toute la durée de la soutenance », mais pas pour un vrai service 24 h sur 24. La suite naturelle serait Render (déjà préparé, il manque la vérification par carte) ou un serveur de l'école.
- **Tunnel « rapide » de Cloudflare** : il est sans compte et sans garantie de disponibilité, et son adresse change à chaque lancement. Un tunnel nommé, avec un compte Cloudflare et un domaine, donnerait une adresse fixe.
- **Latence** : environ 0,5 s par prévision en ligne, à cause de l'aller-retour par Cloudflare.
- **Pas de MLflow en ligne** : le service sert une copie exportée du champion (`MODELE_SOURCE=dossier`), comme dans kind. Le registre reste sur le poste.

## Sources

- Render, offre gratuite sans carte (annonce) : https://render.com/articles/platforms-with-a-real-free-tier-for-developers-in-2026
- Render, carte demandée pour vérification (forum) : https://community.render.com/t/im-not-able-to-deploy-a-web-service/22191 et https://community.render.com/t/use-render-web-service-without-card/23252
- Hugging Face, Spaces Docker payants : https://huggingface.co/docs/hub/en/spaces-overview et https://discuss.huggingface.co/t/docker-sdk-now-marked-as-paid-when-creating-a-new-space/177580/5
- Cloudflare, tunnels rapides : https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/do-more-with-tunnels/trycloudflare/
