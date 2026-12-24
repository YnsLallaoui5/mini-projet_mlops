# adapte de tp-mlops/tp11-projet/web_django/fraude/views.py (TP11)
# Le site appelle l'API cote serveur : la cle d'API ne quitte jamais le serveur Django.
import csv
import datetime

import requests
from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Count, Max, Sum
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.utils import timezone

from .context_processors import noter_etat_api
from .forms import PERISSABLES, SUGGESTIONS_MAGASINS, CommandeForm, FiltreHistorique
from .models import CommandeConseillee


def appeler_api(donnees: dict) -> dict:
    """Un rayon -> /v1/predict ; tous les rayons -> /v1/predict_magasin. Renvoie une reponse commune."""
    corps = {"magasin": donnees["magasin"], "semaine": donnees["semaine"].isoformat(),
             "jours_ouverts": donnees["jours_ouverts"]}
    if donnees["rayon"]:
        route = "/v1/predict"
        corps["rayon"] = donnees["rayon"]
        if donnees["promo"] is not None:               # vide : l'API reprend la promo de la semaine derniere
            corps["promo"] = donnees["promo"]
    else:
        route = "/v1/predict_magasin"
    r = requests.post(settings.API_URL + route, json=corps, timeout=settings.API_TIMEOUT,
                      headers={"X-API-Key": settings.API_KEY}, verify=settings.API_CA)
    r.raise_for_status()                               # 401, 404, 422, 429, 500... -> exception
    d = r.json()
    if donnees["rayon"]:                               # meme forme dans les deux cas : une liste de lignes
        d = {"lignes": [d], "version_modele": d["version_modele"], "id_requete": d["id_requete"],
             "total_commande_conseillee": d["commande_conseillee"],
             "total_regle_4_semaines": d["regle_4_semaines"]}
    return d


def presenter(lignes, version_modele, id_requete, date, semaine) -> dict:
    """Une commande (reponse de l'API ou historique) mise en forme pour la page : chiffres cles,
    tableau par rayon (frais ou sec, marge appliquee, ecart a la regle) et donnees du graphique.
    La marge n'est pas ecrite en dur : elle se lit dans la reponse (commande / prevision - 1)."""
    rangs = []
    for l in lignes:
        get = l.get if isinstance(l, dict) else lambda c, l=l: getattr(l, c, None)
        prev, cmd, regle = get("prevision"), get("commande_conseillee"), get("regle_4_semaines")
        rangs.append({"rayon": get("rayon"), "frais": get("rayon") in PERISSABLES, "promo": get("promo"),
                      "prevision": prev, "commande": cmd, "regle": regle, "ecart": cmd - regle,
                      "marge": (cmd / prev - 1) * 100 if prev else None,
                      "ecart_pct": (cmd - regle) / regle * 100 if regle else None,
                      "ferme": bool(get("magasin_ferme"))})
    rangs.sort(key=lambda x: -x["commande"])           # les plus gros rayons en premier
    total, total_regle = sum(x["commande"] for x in rangs), sum(x["regle"] for x in rangs)
    top = rangs[:10]
    if isinstance(semaine, str):                       # l'API renvoie la semaine en texte (AAAA-MM-JJ)
        semaine = datetime.date.fromisoformat(semaine)
    return {"lignes": rangs, "total": total, "total_regle": total_regle, "ecart": total - total_regle,
            "ecart_pct": (total - total_regle) / total_regle * 100 if total_regle else None,
            "version_modele": version_modele, "id_requete": id_requete, "date": date, "semaine": semaine,
            "graphique": {"rayons": [x["rayon"] for x in top], "modele": [round(x["commande"]) for x in top],
                          "regle": [round(x["regle"]) for x in top]}}


def message_erreur(e: requests.HTTPError) -> str:
    """Une reponse de l'API qui refuse la demande : on dit pourquoi, sans detail technique."""
    code = e.response.status_code
    if code == 404:
        return "Ce magasin ne tient pas ce rayon (aucun historique de ventes)."
    if code == 422:
        return "Demande refusée par le service de prévision (seule la semaine qui suit les dernières " \
               "ventes connues est prévisible)."
    if code == 429:
        return "Trop de demandes en une minute : réessayez dans un instant."
    return ""                                          # 401, 500... : traite comme une panne


def commander(request):
    form = CommandeForm(request.POST or None)
    resultat = erreur = derniere = None
    hors_ligne = False
    if form.is_valid():                                # champs presents et dans les bornes, sinon pas d'appel
        d = form.cleaned_data
        try:
            rep = appeler_api(d)
            CommandeConseillee.objects.bulk_create([CommandeConseillee(
                magasin=d["magasin"], semaine=ligne["semaine"], rayon=ligne["rayon"], promo=ligne["promo"],
                jours_ouverts=d["jours_ouverts"], prevision=ligne["prevision"],
                commande_conseillee=ligne["commande_conseillee"], regle_4_semaines=ligne["regle_4_semaines"],
                version_modele=rep["version_modele"], id_requete=rep["id_requete"])
                for ligne in rep["lignes"]])
            noter_etat_api(True, rep["version_modele"])
            resultat = presenter(rep["lignes"], rep["version_modele"], rep["id_requete"], timezone.now(),
                                 rep["lignes"][0]["semaine"] if rep["lignes"] else d["semaine"])
            resultat["magasin"] = d["magasin"]
        except requests.HTTPError as e:
            erreur = message_erreur(e)
            if not erreur:
                hors_ligne = True
        except requests.RequestException:              # API arretee, delai de 5 s depasse, certificat...
            hors_ligne = True
        if hors_ligne:
            noter_etat_api(False)
            erreur = "Service de prévision indisponible."
            derniere = derniere_commande(d)            # mode hors ligne : la derniere commande, avec sa date
    return render(request, "commandes/commander.html",
                  {"form": form, "resultat": resultat, "erreur": erreur, "derniere": derniere,
                   "hors_ligne": hors_ligne, "suggestions": SUGGESTIONS_MAGASINS})


def derniere_commande(d: dict):
    """Mode hors ligne : la derniere commande conseillee pour ce magasin (et ce rayon), avec sa date."""
    q = CommandeConseillee.objects.filter(magasin=d["magasin"])
    if d["rayon"]:
        q = q.filter(rayon=d["rayon"])
    premiere = q.order_by("-date").first()
    if premiere is None:
        return None
    lignes = q.filter(id_requete=premiere.id_requete)  # toute la demande d'alors
    res = presenter(list(lignes), premiere.version_modele, premiere.id_requete, premiere.date, premiere.semaine)
    res["magasin"] = premiere.magasin
    return res


def exporter_csv(request, id_requete):
    """La commande d'une demande (lue dans l'historique), au format CSV lisible par Excel en francais."""
    lignes = CommandeConseillee.objects.filter(id_requete=id_requete).order_by("rayon")
    if not lignes:
        raise Http404("commande inconnue")
    p = lignes[0]
    rep = HttpResponse(content_type="text/csv; charset=utf-8")
    rep["Content-Disposition"] = f'attachment; filename="commande_magasin{p.magasin}_{p.semaine}_{id_requete}.csv"'
    rep.write("﻿")                                # BOM : Excel reconnait l'UTF-8 (accents)
    w = csv.writer(rep, delimiter=";")
    w.writerow(["magasin", "semaine", "rayon", "frais", "promo", "prevision", "commande_conseillee",
                "regle_4_semaines", "ecart", "version_modele", "id_requete"])
    num = lambda x: f"{x:.1f}".replace(".", ",")       # virgule decimale (Excel en francais)
    for l in lignes:
        w.writerow([l.magasin, l.semaine.isoformat(), l.rayon, "oui" if l.rayon in PERISSABLES else "non",
                    l.promo, num(l.prevision), num(l.commande_conseillee), num(l.regle_4_semaines),
                    num(l.commande_conseillee - l.regle_4_semaines), l.version_modele, l.id_requete])
    return rep


def surveillance(request):
    """Tableau de bord de surveillance du modele : lecture seule de reports/surveillance.csv."""
    from .surveillance import tableau_de_bord
    tdb = tableau_de_bord(settings.SURVEILLANCE_CSV, settings.PARAMS_YAML,
                          alertes_seulement=request.GET.get("alertes") == "1")
    return render(request, "commandes/surveillance.html", {"tdb": tdb})


def historique(request):
    """Une ligne par demande (id_requete), de la plus recente a la plus ancienne ; filtres et pagination."""
    filtre = FiltreHistorique(request.GET or None)
    q = CommandeConseillee.objects.all()
    if filtre.is_valid():
        if filtre.cleaned_data["magasin"]:
            q = q.filter(magasin=filtre.cleaned_data["magasin"])
        if filtre.cleaned_data["semaine"]:
            q = q.filter(semaine=filtre.cleaned_data["semaine"])
    demandes = (q.values("id_requete", "magasin", "semaine", "version_modele")
                 .annotate(date=Max("date"), rayons=Count("id"), total=Sum("commande_conseillee"),
                           total_regle=Sum("regle_4_semaines"))
                 .order_by("-date"))
    page = Paginator(demandes, 20).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return render(request, "commandes/historique.html",
                  {"page": page, "filtre": filtre, "params": params.urlencode(),
                   "suggestions": SUGGESTIONS_MAGASINS})
