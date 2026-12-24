# Bandeau du site : voyant d'etat de l'API et version du modele en service, sur chaque page.
# Delai court (2 s) et resultat garde 30 s en memoire : une page n'attend jamais l'API plus de 2 s,
# et la limite de debit de la cle (LIMITE_PAR_MINUTE) n'est presque pas entamee.
# 2 s et non 1 s : /health repond en 0,1-0,3 s, mais Docker sous Windows a des pics a 1,5 s (mesure du
# 2026-12-18) qui affichaient un faux « hors ligne ». API arretee : connexion refusee, voyant rouge immediat.
# Les routes appelees sont celles qui existent deja : /health (sans cle) et /v1/model-info (avec la cle).
import requests
from django.conf import settings
from django.core.cache import cache

DUREE = 30                       # secondes pendant lesquelles l'etat est reutilise
DELAI_ETAT = 2                   # secondes : le voyant ne doit pas ralentir les pages


def noter_etat_api(en_ligne: bool, version: str | None = None):
    """Appelee aussi par les vues : une prevision reussie ou une panne met le voyant a jour tout de suite."""
    cache.set("api_en_ligne", en_ligne, DUREE)
    if version:
        cache.set("version_modele", str(version), 600)       # relue toutes les 10 min (promotion du lundi)


def interroger_api():
    try:
        r = requests.get(settings.API_URL + "/health", timeout=DELAI_ETAT, verify=settings.API_CA)
        en_ligne = r.status_code == 200
    except requests.RequestException:
        en_ligne = False
    version = None
    if en_ligne and cache.get("version_modele") is None:
        try:
            r = requests.get(settings.API_URL + "/v1/model-info", timeout=DELAI_ETAT, verify=settings.API_CA,
                             headers={"X-API-Key": settings.API_KEY})
            if r.status_code == 200:
                version = r.json().get("version_modele")
        except (requests.RequestException, ValueError):
            pass
    noter_etat_api(en_ligne, version)


def etat_api(request):
    if cache.get("api_en_ligne") is None:
        interroger_api()
    return {"api_en_ligne": cache.get("api_en_ligne", False), "version_modele": cache.get("version_modele")}
