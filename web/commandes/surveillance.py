# Tableau de bord de surveillance : LECTURE SEULE de reports/surveillance.csv (ecrit par le flow Prefect
# hebdomadaire, flows/reentrainement.py) et des seuils de params.yaml. Rien n'est ecrit, aucun chiffre en dur.
import csv
import datetime
import re
import socket
from pathlib import Path

SEUILS_DEFAUT = {"seuil_psi": 0.2, "seuil_wmape_semaine": 0.10}   # si params.yaml est illisible


def fr(x, decimales=1):
    """Nombre au format francais : virgule decimale, espace fine insecable pour les milliers."""
    if x is None:
        return "–"
    texte = f"{x:,.{decimales}f}"
    return texte.replace(",", " ").replace(".", ",").replace("-", "−")    # vrai signe moins


def pct(x, decimales=1):
    return "–" if x is None else f"{fr(x * 100, decimales)} %"


def _nombre(v):
    try:
        return float(v) if v not in ("", None) else None
    except ValueError:
        return None


def _date(v):
    try:
        return datetime.date.fromisoformat(v[:10])
    except (TypeError, ValueError):
        return None


def lire_seuils(params_yaml: Path) -> dict:
    try:
        import yaml
        with open(params_yaml, encoding="utf-8") as f:
            s = yaml.safe_load(f)["surveillance"]
        return {k: float(s[k]) for k in SEUILS_DEFAUT}
    except Exception:
        return dict(SEUILS_DEFAUT)


def message_lisible(alerte: str) -> str:
    """« WMAPE 8.8% pire que la regle (7.5%) » -> « WMAPE 8,8 % pire que la règle (7,5 %) »."""
    a = alerte.replace("[SIMULATION] ", "").strip()
    a = re.sub(r"(\d)\.(\d)", r"\1,\2", a)
    a = re.sub(r"(\d)%", r"\1 %", a)
    return a.replace("regle", "règle")


def lire_cycles(chemin: Path) -> list[dict]:
    """Une entree par ligne du journal, avec les valeurs converties ; la derive simulee est marquee."""
    with open(chemin, encoding="utf-8", newline="") as f:
        lignes = list(csv.DictReader(f))
    cycles = []
    for r in lignes:
        psi = {c[4:]: _nombre(v) for c, v in r.items() if c.startswith("psi_") and _nombre(v) is not None}
        variable_psi = max(psi, key=psi.get) if psi else None
        alertes = [a for a in (r.get("alertes") or "").split(" ; ") if a.strip()]
        decision = (r.get("decision") or "").strip()
        simulee = "simulee" in (r.get("donnees_fin") or "") or "simulee" in decision
        cycles.append({
            "donnees_fin": _date(r.get("donnees_fin")), "semaine": _date(r.get("semaine")),
            "version": (r.get("version_champion") or "").strip(), "candidat": (r.get("candidat") or "").strip(),
            "wmape": _nombre(r.get("wmape")), "wmape_regle": _nombre(r.get("wmape_regle")),
            "biais": _nombre(r.get("biais")), "cout": _nombre(r.get("cout_mad")),
            "cout_regle": _nombre(r.get("cout_mad_regle")),
            "psi": psi, "psi_max": psi[variable_psi] if variable_psi else None, "psi_variable": variable_psi,
            "alertes": [message_lisible(a) for a in alertes], "decision_brute": decision, "simulee": simulee,
        })
    return cycles


def etiquette_decision(c: dict) -> tuple[str, str]:
    """(texte, classe) de l'etiquette coloree : promu (vert), garde/refuse (orange), non evalue (gris)."""
    d = c["decision_brute"].lower()
    if d.startswith("promu"):
        return (f"v{c['candidat']} promue" if c["candidat"] else "promu"), "promu"
    if d.startswith("garde"):
        return (f"v{c['candidat']} refusée, v{c['version']} gardée" if c["candidat"] else "gardé"), "garde"
    if d.startswith("non evaluee") or d.startswith("saute"):
        return "non évalué", "neutre"
    return c["decision_brute"] or "–", "neutre"


def voyant_psi(psi, seuil):
    """vert < seuil/2 (0,1) ; orange de 0,1 au seuil (a surveiller) ; rouge au-dela."""
    if psi is None:
        return "neutre"
    return "rouge" if psi > seuil else "orange" if psi >= seuil / 2 else "vert"


def service_actif(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.2):
            return True
    except OSError:
        return False


def tableau_de_bord(chemin_csv: Path, params_yaml: Path, alertes_seulement: bool = False) -> dict:
    seuils = lire_seuils(params_yaml)
    if not chemin_csv.exists():
        return {"absent": True, "chemin": chemin_csv, "seuils": seuils}
    cycles = lire_cycles(chemin_csv)
    reels = sorted([c for c in cycles if not c["simulee"]], key=lambda c: c["donnees_fin"] or datetime.date.min)
    simulees = [c for c in cycles if c["simulee"]]
    for c in cycles:
        c["decision"], c["decision_classe"] = etiquette_decision(c)
        c["voyant_psi"] = voyant_psi(c["psi_max"], seuils["seuil_psi"])
        c.update({"wmape_fr": pct(c["wmape"]), "wmape_regle_fr": pct(c["wmape_regle"]), "biais_fr": pct(c["biais"]),
                  "cout_fr": fr(c["cout"], 0), "cout_regle_fr": fr(c["cout_regle"], 0),
                  "psi_max_fr": fr(c["psi_max"], 2), "psi_variable_fr": (c["psi_variable"] or "").replace("_", " ")})
    # message du graphique d'erreur, calcule depuis le journal (semaines ou le modele fait pire que la regle)
    pires = [c["donnees_fin"].strftime("%d/%m") for c in reels if c["donnees_fin"] and None not in (c["wmape"], c["wmape_regle"])
             and c["wmape"] > c["wmape_regle"]]
    titre_erreur = ("Erreur par semaine : le modèle fait mieux que la règle" +
                    (f", sauf le {', le '.join(pires)}" if pires else " chaque semaine"))
    dernier = reels[-1] if reels else None
    cartes = None
    if dernier:
        ecart = (dernier["wmape"] - dernier["wmape_regle"]) * 100 if None not in (dernier["wmape"], dernier["wmape_regle"]) else None
        economie = dernier["cout_regle"] - dernier["cout"] if None not in (dernier["cout"], dernier["cout_regle"]) else None
        cartes = {
            "wmape": pct(dernier["wmape"]), "wmape_regle": pct(dernier["wmape_regle"]),
            "ecart_pts": (("+" if ecart > 0 else "−") + fr(abs(ecart)) + " pt") if ecart is not None else "–",
            "meilleur": ecart is not None and ecart <= 0,
            "cout": fr(dernier["cout"], 0), "cout_regle": fr(dernier["cout_regle"], 0),
            "economie": fr(abs(economie), 0) if economie is not None else "–",
            "economie_positive": economie is not None and economie >= 0,
            "psi": fr(dernier["psi_max"], 2), "psi_variable": dernier["psi_variable_fr"],
            "psi_voyant": dernier["voyant_psi"],
            "nb_alertes": sum(1 for c in reels if c["alertes"]), "nb_cycles": len(reels),
        }
    # modele en service apres la derniere decision reelle : le candidat s'il a ete promu, sinon le champion
    en_service = None
    if dernier:
        en_service = dernier["candidat"] if dernier["decision_brute"].lower().startswith("promu") and dernier["candidat"] \
            else dernier["version"]
    graphiques = {
        "dates": [c["donnees_fin"].strftime("%d/%m") if c["donnees_fin"] else "?" for c in reels],
        "wmape": [round(c["wmape"] * 100, 2) if c["wmape"] is not None else None for c in reels],
        "wmape_regle": [round(c["wmape_regle"] * 100, 2) if c["wmape_regle"] is not None else None for c in reels],
        "alerte": [bool(c["alertes"]) for c in reels],
        "cout": [c["cout"] for c in reels], "cout_regle": [c["cout_regle"] for c in reels],
        "psi": [round(c["psi_max"], 4) if c["psi_max"] is not None else None for c in reels],
        "seuil_wmape": seuils["seuil_wmape_semaine"] * 100, "seuil_psi": seuils["seuil_psi"],
    }
    tableau = list(reversed(reels))                     # du plus recent au plus ancien
    if alertes_seulement:
        tableau = [c for c in tableau if c["alertes"]]
    maj = datetime.datetime.fromtimestamp(chemin_csv.stat().st_mtime)
    return {"absent": False, "chemin": chemin_csv, "seuils": seuils,
            "seuil_psi_fr": fr(seuils["seuil_psi"], 1), "seuil_wmape_fr": pct(seuils["seuil_wmape_semaine"], 0),
            "cartes": cartes, "dernier": dernier, "titre_erreur": titre_erreur, "en_service": en_service,
            "semaine_a_prevoir": dernier["donnees_fin"] + datetime.timedelta(days=1) if dernier and dernier["donnees_fin"] else None,
            "mise_a_jour": maj, "graphiques": graphiques, "tableau": tableau, "simulees": simulees,
            "alertes_seulement": alertes_seulement, "nb_lignes": len(cycles),
            "prefect_actif": service_actif(4200), "mlflow_actif": service_actif(5000)}
