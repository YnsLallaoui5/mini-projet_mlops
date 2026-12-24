# Presentation de soutenance v2 (python-pptx), regenerable.
# Usage (racine du depot, .venv active) :
#   python scripts/figures_soutenance.py     # d'abord : figures + docs/figures/chiffres_calcules.json
#   python scripts/make_deck.py
# Sorties : docs/PRESENTATION_SOUTENANCE_v2.pptx, docs/NOTES_ORATEUR.md, docs/SOURCES_CHIFFRES.md,
#           docs/CAPTURES_A_FAIRE.md. L'ancienne docs/PRESENTATION_SOUTENANCE.pptx n'est pas touchee.
# Captures d'ecran : deposer les fichiers dans docs/captures/ (noms listes dans CAPTURES_A_FAIRE.md) puis
# relancer ce script : elles remplacent automatiquement les cadres gris.
# Controles en fin de script : (1) chaque nombre affiche sur une slide figure dans SOURCES_CHIFFRES.md ;
# (2) aucun texte ne deborde de son cadre (mesure avec les vraies polices Calibri / Cambria).
import json
import io
import re
import sys
from pathlib import Path

from PIL import Image, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

sys.stdout.reconfigure(encoding="utf-8")
RACINE = Path(__file__).resolve().parents[1]
DOCS, FIG, REP = RACINE / "docs", RACINE / "docs" / "figures", RACINE / "reports"
CAPT = DOCS / "captures"
SORTIE = Path(sys.argv[1]) if len(sys.argv) > 1 else DOCS / "PRESENTATION_SOUTENANCE_v2.pptx"   # autre chemin si ouvert


def lire(p):
    return json.load(open(p, encoding="utf-8"))


M, B = lire(REP / "metrics.json"), lire(REP / "baseline.json")
FL, H2 = lire(REP / "flaml.json"), lire(REP / "h2o.json")
EX, XA, SE = lire(REP / "exploration.json"), lire(REP / "explicabilite.json"), lire(REP / "sensibilite.json")
CH = lire(FIG / "chiffres_calcules.json")


def fr(x, d=1):
    x = x + (1e-9 if x >= 0 else -1e-9)
    return f"{x:,.{d}f}".replace(",", "\u202f").replace(".", ",").replace("\u202f", " ")


def pc(x, d=1):
    return f"{fr(x * 100, d)}\u00a0%"


# ------------------------------------------------------------------ style
VERT, VERT_F, VERT_C, GRIS, ORANGE, ROUGE, BLEU = "2E7D4F", "1F4D33", "8DBF5A", "5E6E64", "E07A2F", "C0392B", "3D7EA6"
FOND_C, BLANC, NOIR = "EDF3EA", "FFFFFF", "1E2A22"
T_TITRE, T_CORPS, T_PETIT = 28, 18, 12           # titres >= 28 pt, corps >= 18 pt
POLICES = {("Calibri", False): "calibri.ttf", ("Calibri", True): "calibrib.ttf",
           ("Cambria", False): "cambria.ttc", ("Cambria", True): "cambriab.ttf"}
CADRES = []                                     # (slide, texte, police, taille, gras, largeur, hauteur) -> controle
TEXTES = {}                                     # slide -> texte visible (controle des chiffres)


def rgb(h):
    return RGBColor.from_string(h)


prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
VIDE = prs.slide_layouts[6]
NUM = [0]
CPT = [0]


def nouvelle(titre, fond=BLANC, annexe=False):
    s = prs.slides.add_slide(VIDE)
    NUM[0] += 1
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb(fond)
    TEXTES[NUM[0]] = []
    if titre:
        texte(s, 0.55, 0.25, 12.2, 1.15, titre, T_TITRE, gras=True, couleur=VERT_F if fond == BLANC else BLANC,
              police="Cambria", ancre=MSO_ANCHOR.MIDDLE)
    pied = "Annexe" if annexe else "Projet 21 · Prévision des ventes · Oussi & Lallaoui"
    texte(s, 0.55, 7.0, 8, 0.35, pied, T_PETIT, couleur=GRIS if fond == BLANC else "C9D6CC", controle=False)
    texte(s, 12.0, 7.0, 0.8, 0.35, str(NUM[0]), T_PETIT, couleur=GRIS if fond == BLANC else "C9D6CC",
          align=PP_ALIGN.RIGHT, controle=False)
    return s


def texte(s, x, y, w, h, contenu, taille=T_CORPS, gras=False, couleur=NOIR, police="Calibri",
          align=PP_ALIGN.LEFT, ancre=MSO_ANCHOR.TOP, controle=True, puces=False, fond=None):
    """contenu : str, ou liste de paragraphes ; un paragraphe = str ou liste de (texte, {gras, couleur, taille})."""
    if fond:
        f = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        f.adjustments[0] = 0.06
        f.fill.solid(); f.fill.fore_color.rgb = rgb(fond); f.line.fill.background(); f.shadow.inherit = False
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    CPT[0] += 1
    ident = CPT[0]
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = ancre
    for m in ("margin_left", "margin_right"):
        setattr(tf, m, Inches(0.12))
    tf.margin_top = tf.margin_bottom = Inches(0.06)
    paras = contenu if isinstance(contenu, list) else [contenu]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if puces:
            p.space_after = Pt(6)
        runs = para if isinstance(para, list) else [(para, {})]
        brut = ""
        for txt, o in runs:
            r = p.add_run()
            r.text = ("• " if puces and not brut else "") + txt
            brut += r.text
            r.font.size = Pt(o.get("taille", taille))
            r.font.bold = o.get("gras", gras)
            r.font.name = o.get("police", police)
            r.font.color.rgb = rgb(o.get("couleur", couleur))
        if controle:
            CADRES.append((NUM[0], brut, police, max(o.get("taille", taille) for _, o in runs),
                           gras or any(o.get("gras") for _, o in runs), w - 0.24, None, ident))
            TEXTES[NUM[0]].append(brut)
    if controle:
        CADRES.append((NUM[0], None, None, None, None, w - 0.24, h - 0.12, ident))
    return tb


def boite(s, x, y, w, h, titre, sous=None, fond=VERT, couleur=BLANC, taille=T_CORPS):
    contenu = [[(titre, {"gras": True})]] + ([[(sous, {"taille": taille - 2 if taille > 18 else taille})]] if sous else [])
    texte(s, x, y, w, h, contenu, taille, couleur=couleur, align=PP_ALIGN.CENTER, ancre=MSO_ANCHOR.MIDDLE, fond=fond)


def fleche(s, x1, y1, x2, y2, couleur=GRIS):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(couleur)
    c.line.width = Pt(2.25)
    ln = c.line._get_or_add_ln()
    queue = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    ln.append(queue)


def image(s, nom, x, y, w=None, h=None):
    """Image ajustee dans le cadre (x, y, w, h) en gardant ses proportions, centree."""
    chemin = FIG / nom if (FIG / nom).exists() else REP / "xai" / nom
    lw, lh = Image.open(chemin).size
    r = lw / lh
    if w and h:
        if w / h > r:
            w2, h2 = h * r, h
        else:
            w2, h2 = w, w / r
        x, y, w, h = x + (w - w2) / 2, y + (h - h2) / 2, w2, h2
    s.shapes.add_picture(str(chemin), Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)


CAPTURES = []


def capture(s, nom, x, y, w, h, quoi, commande):
    CAPTURES.append((NUM[0], nom, quoi, commande))
    f = CAPT / nom
    if f.exists():
        lw, lh = Image.open(f).size
        r = lw / lh
        w2, h2 = (h * r, h) if w / h > r else (w, w / r)
        s.shapes.add_picture(str(f), Inches(x + (w - w2) / 2), Inches(y + (h - h2) / 2), Inches(w2), Inches(h2))
    else:
        r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        r.fill.solid(); r.fill.fore_color.rgb = rgb("D9D9D9")
        r.line.color.rgb = rgb("A6A6A6"); r.line.dash_style = 4; r.shadow.inherit = False
        texte(s, x, y, w, h, [[("CAPTURE : ", {"gras": True}), (nom, {})]], T_CORPS, couleur="404040",
              align=PP_ALIGN.CENTER, ancre=MSO_ANCHOR.MIDDLE, controle=False)


NOTES = []


def notes(s, duree, message, dis, lire_, interp, questions, transition):
    n = {"slide": NUM[0], "duree": duree, "message": message, "dis": dis, "lire": lire_, "interp": interp,
         "questions": questions, "transition": transition}
    NOTES.append(n)
    q = "\n".join(f"   • {a}\n     → {b}" for a, b in questions)
    s.notes_slide.notes_text_frame.text = (
        f"⏱ Durée : {duree}\n\n🎯 Message clé : {message}\n\n🗣 Ce que je dis :\n{dis}\n\n"
        f"📊 Comment lire la slide :\n{lire_}\n\n💡 Interprétation :\n{interp}\n\n❓ Questions probables du jury :\n{q}\n\n"
        f"➡ Transition : {transition}")


SOURCES = []


def src(slide, chiffre, source):
    """Le numero de slide est celui de la slide en cours (l'argument ne sert que de repere de lecture)."""
    SOURCES.append((NUM[0], chiffre, source))




def encadres(s, resultat, interpretation, cote=True, y0=1.5):
    """Les deux encadres qui accompagnent le visuel : ce qu'on voit, puis ce que cela veut dire."""
    for i, (tit, corps, coul) in enumerate([("Résultat", resultat, VERT_F), ("Interprétation", interpretation, BLEU)]):
        if cote:
            hauteur = (6.75 - y0 - 0.2) / 2
            x, y, w, h = 8.35, y0 + i * (hauteur + 0.2), 4.45, hauteur
        else:
            x, y, w, h = 0.55 + i * 6.25, 5.15, 6.0, 1.65
        texte(s, x, y, w, h, [[(tit, {"gras": True, "couleur": coul})], corps], 18, fond=FOND_C)


def graphe(s, nom, resultat, interpretation, cote=True, y0=1.5):
    """Une seule figure par slide, avec son resultat et son interpretation."""
    if cote:
        image(s, nom, 0.45, y0, 7.7, 6.75 - y0)
    else:
        image(s, nom, 0.45, 1.45, 12.4, 3.55)
    encadres(s, resultat, interpretation, cote, y0)


def ecran(s, nom, quoi, commande, resultat, interpretation, cote=True, y0=1.5):
    """Une seule capture d'ecran d'un outil (MLflow, kind, tableau de surveillance), avec son explication."""
    if cote:
        capture(s, nom, 0.55, y0, 7.6, 6.75 - y0, quoi, commande)
    else:
        capture(s, nom, 0.55, 1.45, 12.2, 3.55, quoi, commande)
    encadres(s, resultat, interpretation, cote, y0)


def chiffres_cles(s, cartes, y=2.5, h=2.35):
    """Trois chiffres cles en grand, sous la rangee d'etapes (slides sans figure)."""
    larg = (12.2 - 0.3 * (len(cartes) - 1)) / len(cartes)
    for i, (v_, l_) in enumerate(cartes):
        texte(s, 0.55 + i * (larg + 0.3), y, larg, h,
              [[(v_, {"taille": 54, "gras": True, "couleur": VERT, "police": "Cambria"})], [(l_, {"taille": 20, "couleur": GRIS})]],
              align=PP_ALIGN.CENTER, ancre=MSO_ANCHOR.MIDDLE, fond=BLANC)


def etapes_haut(s, etapes, y=1.45, h=0.75):
    """Rangee d'etapes (chevrons) au-dessus du visuel."""
    n = len(etapes)
    larg = 12.25 / n
    for i, (t_, c_) in enumerate(etapes):
        sh = s.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(0.55 + i * larg), Inches(y), Inches(larg - 0.03), Inches(h))
        sh.fill.solid(); sh.fill.fore_color.rgb = rgb(c_); sh.line.fill.background(); sh.shadow.inherit = False
        texte(s, 0.55 + i * larg + 0.3, y, larg - 0.6, h, t_, 18, gras=True, couleur=BLANC, align=PP_ALIGN.CENTER,
              ancre=MSO_ANCHOR.MIDDLE)

# =================================================================== chiffres utilises
e = CH["exemple"]
regle_w, mod_w = B["test"]["wmape"], M["test"]["wmape"]
gain = M["gain_mad_test"]

# =================================================================== 1. Titre
s = nouvelle(None, fond=VERT_F)
texte(s, 0.8, 1.2, 11.5, 1.65, "Prévoir les ventes de la semaine pour commander juste", 40, gras=True,
      couleur=BLANC, police="Cambria")
texte(s, 0.8, 2.95, 11.5, 1.0, "Projet 21 · Prévision des ventes par magasin et par rayon, avec une chaîne MLOps complète",
      22, couleur="DCE8DF")
texte(s, 0.8, 4.3, 7.5, 1.6, [[("Oumaima Oussi · Younes Lallaoui", {"gras": True})],
                              "Encadrant : Dr. El Mehdi EL GRAOUI", "EMSI · Soutenance du 18 décembre 2026"],
      20, couleur=BLANC)
texte(s, 8.6, 4.2, 4.0, 1.6, [[(f"−{pc(M['gain_pct_test'])}", {"taille": 44, "gras": True, "couleur": VERT_C, "police": "Cambria"})],
                              [("de coût de commande", {"taille": 20})]], couleur=BLANC, align=PP_ALIGN.RIGHT)
src(1, "−33,6 % de coût", "reports/metrics.json → gain_pct_test = 0,3356")
notes(s, "0:10", "Un modèle qui commande mieux que la règle actuelle, mis en service comme en entreprise.",
      "Bonjour. Nous sommes Oumaima Oussi et Younes Lallaoui. Notre projet répond à une question simple d'une enseigne "
      "de supermarchés : combien commander chaque semaine, dans chaque rayon de chaque magasin. Nous avons construit un "
      "modèle de prévision, mais surtout toute la chaîne qui le met en service : versionnement, API, site, surveillance et "
      "réentraînement automatique chaque lundi. Le chiffre à retenir dès maintenant : le coût des erreurs de commande baisse "
      "d'un tiers par rapport à la règle utilisée aujourd'hui.",
      "Un seul chiffre sur la slide : −33,6 %, en vert à droite. C'est le gain final, expliqué slide 13.",
      "Le gain se mesure en dirhams, pas en précision : c'est ce que demande le sujet 21. Annoncer le résultat dès le début "
      "donne un fil conducteur au jury.",
      [("Ce −33,6 % est-il mesuré sur des données que le modèle n'a pas vues ?",
        "Oui : sur les 8 dernières semaines (19 juin – 13 août 2017), jamais utilisées pour l'entraînement ni les réglages.")],
      "Voici comment ces 20 minutes sont organisées.")

# =================================================================== 2. Plan
s = nouvelle("Plan de la présentation")
blocs = [("1", "Le problème et les données", VERT), ("2", "Démarche et modèles", VERT), ("3", "Résultats et gain en dirhams", VERT),
         ("4", "Mise en production", BLEU), ("5", "Surveillance et réentraînement", ORANGE), ("6", "Explicabilité et équité", VERT_F)]
for i, (n_, t_, c_) in enumerate(blocs):
    x = 0.55 + i * 2.07
    texte(s, x, 1.9, 1.9, 0.9, n_, 36, gras=True, couleur=c_, police="Cambria", align=PP_ALIGN.CENTER)
    boite(s, x, 2.8, 1.9, 1.9, t_, None, fond=c_)
texte(s, 0.55, 5.2, 12.2, 0.6, "Puis la conclusion et vos questions.", 20, couleur=GRIS, align=PP_ALIGN.CENTER)
notes(s, "0:10", "Six parties, du problème métier jusqu'à la surveillance du modèle en service.",
      "Notre présentation suit six parties. D'abord le problème de l'enseigne et les données. Ensuite notre démarche et la "
      "comparaison des modèles, puis les résultats et le gain en dirhams. Nous montrerons ensuite la mise en production : le "
      "registre MLflow, l'API, l'application et le déploiement. Puis la surveillance et le réentraînement automatique du lundi. "
      "Enfin, l'explication d'une prévision et la vérification de l'équité, avant de conclure et de répondre à vos questions.",
      "Six blocs de gauche à droite ; les couleurs reviennent sur les slides de chaque partie.",
      "Le plan suit le chemin d'une prévision : du problème métier au modèle, puis du modèle au service surveillé. Il couvre "
      "tous les points demandés pour la soutenance.",
      [("Où est la démonstration ?",
        "Dans les parties 4 et 5 : registre MLflow, API, application avec une erreur volontaire, flow Prefect et tableau de surveillance.")],
      "Commençons par le problème de l'enseigne.")


# =================================================================== 3. Problematique
s = nouvelle("Peut-on commander mieux que « la moyenne des 4 dernières semaines » ?")
texte(s, 0.55, 1.55, 6.3, 3.6, [
    [("Chaque lundi : ", {"gras": True}), (f"{EX['magasins']} magasins × {EX['rayons']} rayons à commander.", {})],
    [("Trop bas : ", {"gras": True, "couleur": ROUGE}), ("rupture, 2 MAD par unité manquante.", {})],
    [("Trop haut : ", {"gras": True, "couleur": ORANGE}), ("invendu, 3 MAD (frais) ou 0,3 MAD (sec).", {})],
    [("Aujourd'hui : ", {"gras": True}), (f"la règle se trompe de {pc(regle_w, 2)}.", {})]], 20, puces=True)
crit = [("WMAPE ≤ 7,3 %", "erreur de prévision"), ("Coût −10 %", "par rapport à la règle"),
        ("Frais : pas pire", "que la règle")]
for i, (a_, b_) in enumerate(crit):
    texte(s, 7.3, 2.05 + i * 1.55, 5.45, 1.35, [[(a_, {"taille": 28, "gras": True, "couleur": VERT, "police": "Cambria"})],
                                               [(b_, {"taille": 18, "couleur": GRIS})]], fond=FOND_C, ancre=MSO_ANCHOR.MIDDLE)
texte(s, 7.3, 1.45, 5.45, 0.55, "Nos 3 critères de succès, fixés avant d'entraîner", 18, couleur=GRIS, gras=True)
src(3, "54 magasins × 33 rayons", "reports/exploration.json → magasins, rayons")
src(3, "2 MAD ; 3 MAD ; 0,3 MAD", "params.yaml → cout.rupture, invendu_perissable, invendu_non_perissable")
src(3, "8,63 %", "reports/baseline.json → test.wmape = 0,0863")
src(3, "WMAPE ≤ 7,3 %", "params.yaml → validation.seuil_wmape = 0,073")
src(3, "Coût −10 %", "params.yaml → validation.gain_cout_min = 0,10")
notes(s, "0:35", "La question : un modèle peut-il commander mieux que la règle actuelle, en dirhams ?",
      "Une enseigne passe ses commandes chaque lundi, pour 54 magasins et 33 rayons. Si elle commande trop peu, le rayon est "
      "vide et la vente est perdue : nous comptons 2 dirhams par unité manquante. Si elle commande trop, les produits frais "
      "sont jetés, 3 dirhams par unité, et les produits secs sont stockés, 0,3 dirham. Aujourd'hui, elle commande la moyenne "
      "des 4 dernières semaines, qui se trompe de 8,63 %. Avant d'entraîner quoi que ce soit, nous avons fixé trois critères : "
      "une erreur inférieure ou égale à 7,3 %, un coût réduit d'au moins 10 %, et pas de dégradation sur les rayons frais.",
      "À gauche, le contexte en 4 puces. À droite, les 3 cartes vertes : ce sont les critères que l'on cochera à la conclusion.",
      "Les coûts sont asymétriques : une rupture coûte 2 MAD mais un invendu sec seulement 0,3 MAD. La meilleure commande "
      "n'est donc pas la prévision moyenne, ce qui justifie plus loin la marge k. 7,3 % correspond à 15 % de mieux que la règle "
      "(8,6 % × 0,85).",
      [("D'où viennent les coûts de 2, 3 et 0,3 MAD ?",
        "Ce sont des hypothèses du cadrage, dans params.yaml ; slide 13, on les divise et multiplie par 2 : le gain reste ≥ 24,9 %."),
       ("Pourquoi le WMAPE et pas le RMSE ou le MAPE ?",
        "Le WMAPE pèse chaque erreur selon le volume : un écart sur GROCERY I compte plus que sur BOOKS, comme en magasin ; "
        "le MAPE explose sur les petits rayons.")],
      "Voyons maintenant sur quelles données nous avons travaillé.")

# =================================================================== 4. Donnees
s = nouvelle(f"5 fichiers réels Kaggle : {fr(EX['lignes'], 0)} lignes de ventes, de 2013 à 2017")
F = CH["fichiers"]
lignes = [("train.csv", "ventes par jour, magasin, rayon, promo", F["train.csv"]["lignes"]),
          ("stores.csv", "ville, région, type, cluster", F["stores.csv"]["lignes"]),
          ("holidays_events.csv", "jours fériés et événements", F["holidays_events.csv"]["lignes"]),
          ("oil.csv", "prix du pétrole (Équateur)", F["oil.csv"]["lignes"]),
          ("transactions.csv", "tickets : non utilisé (inconnu à la commande)", F["transactions.csv"]["lignes"])]
tbl = s.shapes.add_table(6, 3, Inches(0.55), Inches(1.6), Inches(12.2), Inches(3.6)).table
for j, (t_, w_) in enumerate([("Fichier", 3.2), ("Rôle", 6.6), ("Lignes", 2.4)]):
    tbl.columns[j].width = Inches(w_)
for i, row in enumerate([("Fichier", "Rôle", "Lignes")] + [(a, b_, fr(c, 0)) for a, b_, c in lignes]):
    for j, v_ in enumerate(row):
        c = tbl.cell(i, j)
        c.text = v_
        para = c.text_frame.paragraphs[0]
        para.font.size = Pt(T_CORPS); para.font.name = "Calibri"; para.font.bold = (i == 0 or j == 0)
        para.font.color.rgb = rgb(BLANC if i == 0 else NOIR)
        para.alignment = PP_ALIGN.RIGHT if j == 2 else PP_ALIGN.LEFT
        c.fill.solid(); c.fill.fore_color.rgb = rgb(VERT_F if i == 0 else (FOND_C if i % 2 else BLANC))
        TEXTES[NUM[0]].append(v_)
for i, (v_, l_) in enumerate([(fr(CH["ventes_hebdo"]["series"], 0), "séries magasin × rayon"),
                              (str(CH["ventes_hebdo"]["semaines"]), "semaines étudiées"),
                              (fr(CH["ventes_hebdo"]["lignes"], 0), "lignes par semaine")]):
    texte(s, 0.55 + i * 4.1, 5.45, 4.0, 1.3, [[(v_, {"taille": 30, "gras": True, "couleur": VERT, "police": "Cambria"})],
                                              [(l_, {"taille": 18, "couleur": GRIS})]])
src(4, "3 000 888 lignes ; 2013 à 2017", "reports/exploration.json → lignes, premiere_date 2013-01-01, derniere_date 2017-08-15")
for k_, v_ in F.items():
    src(4, f"{k_} : {fr(v_['lignes'], 0)} lignes", "docs/figures/chiffres_calcules.json → fichiers (compté par scripts/figures_soutenance.py)")
src(4, "1 729 séries ; 175 semaines ; 259 394 lignes", "chiffres_calcules.json → ventes_hebdo (data/prepared/ventes_hebdo.parquet) ; identique à exploration.json → series_hebdo, semaines, lignes_hebdo")
src(4, "transactions non utilisé", "CADRAGE.md, tableau des fichiers (« inconnu au moment de la commande »)")
notes(s, "0:20", "Des données réelles et volumineuses : 3 millions de lignes, 1 729 séries à prévoir.",
      "Nos données viennent du concours Kaggle Favorita, une chaîne de supermarchés en Équateur. Le fichier principal contient "
      "3 millions de lignes : les ventes de chaque rayon, dans chaque magasin, chaque jour, avec le nombre d'articles en "
      "promotion. Trois fichiers complètent le contexte : les magasins, les jours fériés et le prix du pétrole. Nous "
      "n'utilisons pas les transactions, car le nombre de tickets n'est pas connu au moment de passer la commande. Après "
      "regroupement par semaine, il reste 1 729 séries à prévoir, sur 175 semaines.",
      "Le tableau se lit ligne par ligne : fichier, rôle, volume. Pointer train.csv (3 millions) puis les 3 chiffres verts en bas.",
      "Refuser transactions.csv est un choix anti-fuite : une variable inconnue le lundi matin donnerait un excellent score en "
      "test mais serait inutilisable en production. Il y a 1 729 séries et non 54 × 33 = 1 782, car certains magasins n'ont "
      "pas tous les rayons.",
      [("Pourquoi travailler à la semaine et pas au jour ?",
        "Les commandes sont hebdomadaires : prévoir le jour ajouterait du bruit sans servir la décision."),
       ("Où sont versionnées les données ?",
        "Dans DVC (data/raw.dvc), avec un remote local C:\\dvcstore-ventes et le tag Git v1-donnees.")],
      "Que racontent ces données ?")

# =================================================================== 5. Exploration
cr = CH["ventes_hebdo"]["croissance"]
s = nouvelle(f"Les ventes augmentent de {fr(cr * 100, 0)} % en 3 ans, avec un pic chaque décembre")
graphe(s, "exploration_ventes_hebdo.png",
       f"+{fr(cr * 100, 0)} % entre le début et la fin de la période, à périmètre constant (47 magasins, 17 rayons). "
       f"3 rayons font {fr(CH['part_top3'] * 100, 0)} % des ventes.",
       "La demande monte : la moyenne des 4 dernières semaines est toujours en retard. Le modèle doit suivre ce niveau.")
src(5, "+24 % en 3 ans (47 magasins, 17 rayons)", "chiffres_calcules.json → ventes_hebdo.croissance = 0,2412 et perimetre_croissance (13 premières contre 13 dernières semaines)")
src(5, "3 rayons = 65 %", "chiffres_calcules.json → part_top3 = 0,6473 (GROCERY I 30,6 %, BEVERAGES 21,0 %, PRODUCE 13,2 %)")
notes(s, "0:25", "La demande croît et elle est saisonnière : une moyenne mobile arrive toujours en retard.",
      "Ce graphique montre les ventes totales chaque semaine, sur un périmètre constant de 47 magasins et 17 rayons enregistrés "
      "sans interruption. Deux choses se voient. Les ventes montent : 24 % de plus en fin de période qu'au début. Et chaque "
      "décembre, il y a un pic net. Par ailleurs, trois rayons, GROCERY I, BEVERAGES et PRODUCE, font 65 % des unités vendues : "
      "c'est là que se joue l'essentiel du coût. Une règle qui recopie la moyenne des 4 dernières semaines est donc toujours en "
      "retard sur une demande qui monte.",
      "Axe horizontal : les semaines de 2014 à 2017 ; vertical : millions d'unités. Les zones bleue et orange à droite sont la "
      "validation et le test.",
      "La croissance explique deux choix : la règle sous-commande, et un modèle à arbres sur les ventes brutes ne sait pas "
      "prédire au-delà des valeurs vues. D'où notre cible en ratio (slide 11). Sur toutes les séries, le total brut "
      "afficherait environ +90 %, faussé par des mois non enregistrés (PRODUCE, BEVERAGES).",
      [("Pourquoi ce périmètre de 47 magasins ?",
        "Ce sont les magasins déjà ouverts la première semaine ; les 7 autres apparaissent plus tard : les compter ferait passer des ouvertures pour de la croissance."),
       ("Et l'effet des promotions ?",
        "Avec 3 fois plus d'articles en promo que d'habitude, un rayon vend 4 % au-dessus de sa moyenne récente (médiane) ; "
        "la promo relative est la 6e variable de SHAP.")],
      "Ces données cachent aussi des pièges.")

# =================================================================== 6. Pieges
s = nouvelle("Un magasin fermé vend 0 : ce n'est pas une demande nulle, on retire ces jours")
graphe(s, "piege_magasin18.png",
       f"Magasin 18 : 0 vente pendant 110 jours en 2016. Retirés au total : {fr(EX['jours_fermes_periode_etude'], 0)} jours "
       f"fermés et {fr(EX['lignes_zero_run_56j_periode_etude'], 0)} lignes de rayons non tenus.",
       "Gardés, ces zéros apprendraient au modèle à sous-commander. La promo n'existe pas avant avril 2014 : on démarre au 7 avril 2014.")
src(6, "Magasin 18 : 110 jours", "reports/exploration.json → magasin_18_fermeture (2016-08-15 → 2016-12-02), jours_fermes_autres_par_magasin['18'] = 110")
src(6, "3 869 jours ; 248 843 lignes", "reports/exploration.json → jours_fermes_periode_etude, lignes_zero_run_56j_periode_etude")
src(6, "départ au 7 avril 2014 ; promo absente avant avril 2014", "params.yaml → donnees.debut = 2014-04-07 ; exploration.json → promo_non_nulle_avant_2014_04 = 0")
notes(s, "0:35", "Les fermetures et les rayons non enregistrés sont retirés explicitement, car un zéro n'y est pas une demande.",
      "Le sujet nous prévenait : les fermetures et les promotions faussent tout. Voici le magasin 18 : il vend zéro pendant 110 "
      "jours, d'août à décembre 2016. Il était fermé. Si on gardait ces zéros, le modèle croirait que personne n'achète et "
      "apprendrait à sous-commander. Sur toute la période, nous retirons 3 869 jours de magasins fermés, et le nombre de jours "
      "ouverts devient une variable. De même, un rayon à zéro pendant au moins 56 jours n'est pas tenu : 248 843 lignes "
      "retirées. Enfin, la promotion n'est pas enregistrée avant avril 2014 : nous démarrons au 7 avril.",
      "Ventes du magasin 18 par jour ; la zone rouge est la fermeture. Les deux autres traitements sont écrits dans les encadrés.",
      "Limite à assumer : la règle des 56 jours ne retire pas tout. Pendant des trous d'enregistrement de PRODUCE, certains "
      "magasins gardent des valeurs quasi nulles mais non nulles : 881 lignes, 0,38 % de l'entraînement, toutes en 2014-2015. "
      "Le test (2017) n'est pas touché.",
      [("Pourquoi 56 jours ?",
        "Au-delà de 8 semaines à zéro, ce n'est plus un creux de demande ; à 28 ou 90 jours, on retirerait 274 994 ou 237 093 "
        "lignes : la conclusion ne change pas."),
       ("Et les jours fériés ?",
        "Traités par type : Local = ville, Regional = province, National = tout le pays ; jour transféré = jour travaillé ; plus le séisme d'avril 2016.")],
      "Une fois les données propres, comment mesurer une erreur ?")


# =================================================================== 7. Methodologie
s = nouvelle("On compte l'erreur en unités, puis en dirhams")
for x_, w_, t_, d_, c_ in [(0.55, 3.6, "Entraînement", "jusqu'au 23/04/2017", VERT), (4.2, 1.5, "Validation", "8 semaines", BLEU),
                           (5.75, 1.5, "Test", "8 semaines", ORANGE)]:
    boite(s, x_, 1.6, w_ - 0.05, 1.2, t_, d_, fond=c_)
texte(s, 0.55, 3.05, 6.7, 2.1, [
    [("WMAPE", {"gras": True}), (" = somme des |erreurs| ÷ ventes totales", {})],
    [("Coût", {"gras": True}), (" = manque × 2 + invendu × 3 ou 0,3 MAD", {})],
    [("Découpage dans le temps, jamais au hasard", {})]], 20, puces=True)
texte(s, 7.6, 1.55, 5.15, 5.2, [
    [("Exemple réel", {"gras": True, "couleur": VERT_F})],
    [(f"DAIRY, magasin 44, semaine du 7 août 2017 : {fr(e['ventes'], 0)} vendus", {})],
    [("Règle : ", {"gras": True}), (f"{fr(e['regle'], 0)} → {fr(e['ecart_regle'], 0)} en trop × 3 = ", {}),
     (f"{fr(e['cout_regle_mad'], 0)} MAD", {"gras": True, "couleur": ROUGE})],
    [("Modèle : ", {"gras": True}), (f"{fr(e['prevision'], 0)} → {fr(e['ecart_modele'], 0)} en trop × 3 = ", {}),
     (f"{fr(e['cout_modele_mad'], 0)} MAD", {"gras": True, "couleur": VERT})]], 19, fond=FOND_C)
src(7, "Entraînement jusqu'au 23/04/2017 ; validation 8 semaines ; test 8 semaines", "params.yaml → decoupage ; reports/baseline.json → validation.du 2017-04-24, test.du 2017-06-19")
src(7, "2 MAD ; 3 ; 0,3 MAD", "params.yaml → cout")
src(7, "Exemple : DAIRY, magasin 44, 15 996 vendus ; règle 18 082 ; modèle 16 993", "reports/explicabilite.json → cas (ventes_reelles, regle_4_semaines = 18081,5, prevision = 16993,3) ; recalculé dans chiffres_calcules.json → exemple")
src(7, "2 086 et 997 en trop ; 6 256 et 2 992 MAD", "chiffres_calcules.json → exemple (src/metriques.cout_mad, DAIRY périssable, k = 0)")
notes(s, "0:45", "Le WMAPE mesure l'erreur en unités, le coût en MAD mesure ce qu'elle coûte : on décide sur le coût.",
      "Nous découpons le temps : le modèle apprend jusqu'au 23 avril 2017, nous réglons sur les 8 semaines suivantes, et nous "
      "notons sur les 8 dernières, qu'il n'a jamais vues. Deux mesures. Le WMAPE : la somme des erreurs en unités, divisée par "
      "les ventes. Puis le coût : chaque unité manquante coûte 2 dirhams, chaque invendu 3 dirhams pour le frais. Exemple réel : "
      "DAIRY au magasin 44, la semaine du 7 août, 15 996 pots vendus. La règle en commandait 18 082 : 2 086 jetés, 6 256 "
      "dirhams. Le modèle en prévoyait 16 993 : 997 en trop, 2 992 dirhams. Moitié moins.",
      "À gauche la frise du découpage, puis les deux formules. À droite, l'exemple : comparer les deux montants en couleur.",
      "Un découpage aléatoire mélangerait passé et futur : le modèle verrait la semaine suivante via les lags, c'est une fuite. "
      "Ici, toutes les variables sont connues le lundi matin (lags d'au moins 1 semaine). L'exemple montre que le gain en MAD "
      "dépend du type de rayon : sur le frais, chaque unité en trop coûte 10 fois plus que sur le sec.",
      [("Pourquoi ne pas faire de validation croisée ?",
        "Sur une série temporelle, une validation croisée classique mélange le futur et le passé ; nous gardons un découpage "
        "temporel strict, imposé aussi à H2O (nfolds = 0)."),
       ("Le WMAPE de 6,89 % est-il le même en validation ?",
        "Non : 8,35 % en validation contre 9,69 % pour la règle ; les deux périodes montrent le même écart en faveur du modèle.")],
      "Voici la chaîne d'outils qui produit et sert ces prévisions.")

# =================================================================== 8. Architecture
s = nouvelle("Un outil du cours à chaque étape, et une boucle qui tourne chaque lundi")
haut = [("Données", "DVC · TP4", GRIS), ("Entraînement", "DVC, MLflow · TP1-2", VERT), ("AutoML", "FLAML, H2O · TP6", VERT),
        ("Registre", "MLflow alias · TP3", VERT), ("API", "FastAPI, Docker · TP9-10", VERT_F), ("Interfaces", "Django, Flutter · TP11", VERT_F)]
for i, (t_, d_, c_) in enumerate(haut):
    x = 0.55 + i * 2.07
    boite(s, x, 1.7, 1.8, 1.55, t_, d_, fond=c_)
    if i < len(haut) - 1:
        fleche(s, x + 1.82, 2.47, x + 2.05, 2.47)
bas = [("Lundi 6 h", "Prefect · TP7", ORANGE, 2.62), ("Surveillance", "PSI, WMAPE", BLEU, 5.0), ("Alerte", "Node-RED · TP7", ROUGE, 7.38),
       ("Explicabilité", "SHAP, LIME, Fairlearn · TP8", VERT_F, 10.2)]
for t_, d_, c_, x in bas:
    boite(s, x, 4.15, 2.2, 1.45, t_, d_, fond=c_)
fleche(s, 4.84, 4.87, 4.98, 4.87)
fleche(s, 7.22, 4.87, 7.36, 4.87)
fleche(s, 3.72, 4.13, 3.72, 3.28, ORANGE)
fleche(s, 6.6, 3.28, 6.6, 4.13, GRIS)
texte(s, 0.55, 5.95, 12.2, 0.8, "Le flow réentraîne, compare au champion et ne promeut un modèle que s'il coûte moins cher.", 20,
      couleur=GRIS, align=PP_ALIGN.CENTER)
src(8, "TP1 à TP11 ; lundi 6 h", "CLAUDE.md (tableau des TP) et docs/INVENTAIRE_TP.md ; cron « 0 6 * * 1 » : README.md (déploiement Prefect hebdo)")
notes(s, "0:25", "Chaque exigence du sujet est tenue par un outil vu en TP, et la boucle du lundi relie tout.",
      "Voici la chaîne complète. En haut, le chemin d'une prévision : les données versionnées par DVC, l'entraînement tracé "
      "dans MLflow, la comparaison avec deux AutoML, le registre où l'alias champion désigne le modèle en service, puis l'API "
      "dans Docker, appelée par le site Django et l'application Flutter. En bas, la boucle : chaque lundi à 6 heures, Prefect "
      "lance le flow, qui surveille le champion, alerte Node-RED si besoin, réentraîne, et ne promeut un nouveau modèle que s'il "
      "coûte moins cher. Chaque brique vient d'un TP du module.",
      "Lire le haut de gauche à droite, puis la boucle du bas. La flèche orange montre que le flow met à jour le registre.",
      "Le code des TP a été copié puis adapté (en-tête « adapte de … (TPn) » dans chaque fichier) : c'est la méthode demandée. "
      "La boucle ferme la chaîne : sans elle, le modèle vieillirait sans que personne ne le voie.",
      [("Pourquoi Prefect plutôt qu'un simple planificateur Windows ?",
        "Prefect garde l'historique de chaque exécution, réessaie en cas d'échec et s'affiche sur le port 4200 : c'est l'outil du TP7."),
       ("Que se passe-t-il si Node-RED est arrêté ?",
        "Le flow continue ; l'alerte est aussi écrite dans le journal de surveillance (reports/surveillance.csv).")],
      "Entrons dans la partie entraînement, avec une démonstration.")

# =================================================================== 9. DVC + MLflow runs
s = nouvelle("dvc repro rejoue le pipeline ; MLflow garde la trace de 30 entraînements")
etapes_haut(s, [("prepare", GRIS), ("baseline", GRIS), ("features", VERT), ("train", VERT), ("evaluate", VERT),
                ("sensibilite", VERT)])
chiffres_cles(s, [("6", "étapes DVC rejouées par dvc repro"), ("30", "entraînements tracés dans MLflow"),
                  ("18", "versions du modèle au registre")])
encadres(s, "6 étapes rejouées par une seule commande. 30 entraînements tracés (15 demandés), tous évalués par le même code.",
         "Chaque modèle a ses paramètres, ses données et ses scores : on peut prouver d'où vient le modèle en service.", cote=False)
src(9, "6 étapes ; 18 versions", "dvc.yaml → stages prepare, baseline, features, train, evaluate, sensibilite ; mlflow.db → model_versions (ventes : 18)")
src(9, "30 entraînements ; 15 demandés", "mlflow.db → expériences ventes (22 runs) + ventes-j2 (8) ; sujet : au moins 15 exécutions")
notes(s, "1:00", "Le pipeline est rejouable et chaque entraînement est tracé.",
      "Démonstration. En haut, les six étapes du pipeline DVC. Je lance dvc repro : DVC compare les empreintes du code, des "
      "données et des paramètres. Rien n'a changé, donc il saute les étapes et reprend ses résultats en cache, en quelques "
      "secondes. Dans MLflow, voici nos 30 entraînements, deux fois plus que les 15 demandés : variantes de cible, de perte, "
      "d'hyperparamètres, plus FLAML et H2O. Je coche les meilleurs et je compare leur erreur et leur coût. Comme tous sont "
      "évalués par le même code, la comparaison est honnête.",
      "Chevrons : gris = préparation et règle actuelle, vert = modèle. Dessous, les trois chiffres clés ; en démonstration, on montre MLflow en direct.",
      "Le cache DVC n'est pas qu'un gain de temps : au dernier cycle du lundi, les entrées étaient identiques à celles de la v7 ; "
      "DVC a restauré le même modèle au lieu de le réentraîner. La v18 en service est donc exactement la v7.",
      [("Que contient un run MLflow ?",
        "Les paramètres (params.yaml), les métriques de validation et de test, le modèle, et des fichiers comme MODEL_CARD.md."),
       ("Pourquoi DVC et pas seulement Git ?",
        "Git ne versionne pas 116 Mo de données ; DVC garde leur empreinte dans Git et les fichiers dans le remote C:\\dvcstore-ventes.")],
      "Parmi ces runs, quelles approches avons-nous comparées ?")

# =================================================================== 10. Comparaison des modeles
s = nouvelle("LightGBM est le seul modèle sous l'objectif de 7,3 % d'erreur")
graphe(s, "comparaison_wmape.png",
       f"LightGBM {pc(M['test']['wmape'], 2)}. H2O {pc(H2['test']['wmape'], 2)} : mieux que la règle, mais au-dessus de "
       f"l'objectif. FLAML {pc(FL['test']['wmape'], 2)} : pire que la règle ({pc(regle_w, 2)}).",
       "Les AutoML prédisent les ventes brutes : un arbre ne prévoit pas au-delà de ce qu'il a vu, donc il rate la croissance.")
src(10, "8,63 % ; 8,95 % ; 7,75 % ; 6,89 % ; objectif 7,3 %", "baseline.json, flaml.json, h2o.json, metrics.json → test.wmape ; params.yaml → validation.seuil_wmape")
notes(s, "0:35", "La façon de poser le problème compte plus que la recherche automatique : seul notre LightGBM passe l'objectif.",
      "Nous avons comparé quatre approches sur les mêmes 8 semaines de test. La règle actuelle se trompe de 8,63 %. FLAML, qui "
      "a essayé 30 LightGBM, fait 8,95 % : pire que la règle. H2O, dont le meilleur modèle est une forêt aléatoire, fait 7,75 % : "
      "mieux que la règle, mais au-dessus de l'objectif de 7,3 %. Notre LightGBM fait 6,89 %, sous l'objectif. C'est aussi le "
      "moins cher : 3,89 millions de dirhams de coût, contre 4,39 pour H2O et 4,94 pour FLAML. Les deux AutoML sont donc refusés.",
      "Une barre par approche ; la ligne pointillée est l'objectif de 7,3 %. Seule la barre verte passe dessous.",
      "FLAML et H2O apprennent les ventes brutes. Or les ventes croissent ; un arbre ne prédit jamais au-delà des valeurs vues à "
      "l'entraînement, d'où la sous-prévision de FLAML (biais −2,08 %). H2O moyenne beaucoup d'arbres : presque sans biais "
      "(−0,10 %) mais moins précis. FLAML échoue aussi sur les rayons frais.",
      [("Pourquoi ne pas avoir donné la cible en ratio aux AutoML ?",
        "Pour comparer avec leur usage standard du TP6 ; c'est noté comme piste dans reports/comparaison_automl.md."),
       ("H2O coûte moins que la règle : pourquoi le refuser ?",
        "Il ne passe pas l'objectif (7,75 %) et il dépend de Java et d'un serveur qui perd ses modèles au redémarrage.")],
      "Regardons comment notre modèle transforme une prévision en commande.")

# =================================================================== 11. Modele retenu : marge k
s = nouvelle("La commande ajoute une marge k : 0 % pour le frais, +17 % pour le sec")
graphe(s, "modele_marge_k.png",
       f"LightGBM, 30 variables, prédit ventes ÷ moyenne des 4 semaines. Coût minimal à k = "
       f"{fr(M['k_commande']['perissable'] * 100, 0)} % (frais) et +{fr(M['k_commande']['non_perissable'] * 100, 0)} % (sec).",
       "Une rupture coûte 2 MAD, un invendu sec 0,3 MAD : mieux vaut commander un peu plus. Un invendu frais coûte 3 MAD : pas de marge.")
src(11, "30 variables", "src/variables.py → VARIABLES (30) ; models/model.pkl → n_features_in_ = 30")
src(11, "k = 0 % et +17 %", "reports/metrics.json → k_commande ; recalculé sur la validation : chiffres_calcules.json → k_validation")
src(11, "2 MAD ; 0,3 MAD ; 3 MAD", "params.yaml → cout")
notes(s, "0:30", "Le modèle prévoit, la marge k transforme la prévision en commande la moins coûteuse.",
      "Notre modèle est un LightGBM à 30 variables. Au lieu de prédire des unités, de 1 à plus de 200 000 par semaine, il "
      "prédit un ratio : les ventes divisées par la moyenne des 4 dernières semaines. Ce ratio tourne autour de 1, un seul "
      "modèle sert donc tous les rayons et suit la croissance. Ensuite, la commande n'est pas la prévision. Sur la validation, "
      "nous avons cherché la marge qui coûte le moins : 0 % pour les produits frais, 17 % pour les autres. Ce graphique montre "
      "le coût selon la marge : le point bas de chaque courbe donne k.",
      "Axe horizontal : la marge ajoutée à la prévision ; vertical : le coût sur la validation. Courbe verte = frais, orange = sec ; "
      "les points marquent le minimum.",
      "C'est la logique du « vendeur de journaux » : on commande au quantile 2 ÷ (2 + coût de l'invendu). Pour le sec, "
      "2 ÷ 2,3 = 87 % : viser haut, d'où +17 %. Pour le frais, 2 ÷ 5 = 40 % : viser à peine sous la médiane, d'où k = 0. "
      "Le biais de −2 % du modèle est ainsi compensé là où c'est rentable.",
      [("Pourquoi LightGBM ?",
        "Rapide (1 200 arbres en quelques minutes), il gère les catégories (magasin, rayon) et les valeurs manquantes."),
       ("Quelles sont les 30 variables ?",
        "Ventes passées et moyennes (9), promotions (4), calendrier (9), contexte (8 : magasin, rayon, type, ville, région, "
        "cluster, frais, pétrole) ; toutes connues le lundi matin.")],
      "Avec ces choix, quels résultats sur le test ?")

# =================================================================== 12. Resultats
s = nouvelle(f"Le modèle réduit l'erreur de {fr(CH['reduction_erreur'] * 100, 0)} %, et de "
             f"{fr(CH['reduction_erreur_frais'] * 100, 0)} % sur le frais")
graphe(s, "resultats_globaux.png",
       f"Tous rayons : {pc(regle_w, 2)} → {pc(mod_w, 2)}. Frais : {pc(B['test']['wmape_perissable'], 2)} → "
       f"{pc(M['test']['wmape_perissable'], 2)}. Meilleur que la règle dans {CH['rayons_modele_meilleur']} rayons sur "
       f"{CH['rayons_compares']}.",
       "Les rayons frais sont réguliers et volumineux : le modèle voit venir promos et fériés, la moyenne réagit en retard.")
src(12, "−20 % ; −26 % sur le frais", "chiffres_calcules.json → reduction_erreur = 0,2016, reduction_erreur_frais (metrics.json et baseline.json)")
src(12, "8,63 → 6,89 % ; frais 6,01 → 4,46 %", "baseline.json, metrics.json → test.wmape, test.wmape_perissable")
src(12, "28 rayons sur 33", "chiffres_calcules.json → rayons_modele_meilleur, rayons_compares (evaluate_par_rayon.csv contre baseline_par_rayon.csv)")
notes(s, "0:35", "Le gain est large et touche surtout les produits frais, qui coûtent le plus cher en invendus.",
      "Sur le test, l'erreur passe de 8,63 à 6,89 % : 20 % de mieux. Sur les rayons frais, elle passe de 6,01 à 4,46 %, "
      "26 % de mieux : c'était notre troisième critère. Sur les autres rayons, de 9,93 à 8,09 %. Rayon par rayon, le modèle "
      "fait mieux que la règle dans 28 rayons sur 33. Les cinq où il perd sont de petits rayons : BOOKS n'a vendu que 67 livres "
      "en 8 semaines, une erreur de quelques unités y fait des centaines de points.",
      "Pour chaque groupe, barre grise = règle des 4 semaines, barre verte = modèle ; plus bas, c'est mieux.",
      "Pourquoi mieux sur le frais : séries volumineuses et régulières, où la moyenne de 4 semaines réagit en retard aux "
      "promotions et aux fériés, alors que le modèle les voit venir. Le modèle sous-prévoit de 2 % (biais −2,0 %, règle +1,5 %), "
      "mais la marge k le compense dans la commande.",
      [("Le modèle est pire sur 5 rayons : est-ce grave ?",
        "Ils pèsent très peu : LADIESWEAR, le plus gros, vend 34 255 unités en 8 semaines, contre 13,9 millions pour GROCERY I."),
       ("Un biais négatif, n'est-ce pas des ruptures ?",
        "Sur la prévision oui, mais la commande ajoute +17 % sur le sec : le biais de la commande devient +9 %, au bon niveau pour le coût.")],
      "Et en dirhams, combien cela rapporte-t-il ?")

# =================================================================== 13. Gain
s = nouvelle(f"{fr(gain / 1e6, 2)} M MAD économisés en 8 semaines, soit −{pc(M['gain_pct_test'])} de coût")
graphe(s, "gain_cascade.png",
       f"Coût {fr(B['test']['cout_mad'] / 1e6, 2)} → {fr(M['test']['cout_mad'] / 1e6, 2)} M MAD : "
       f"{fr(CH['gain_marge'] / 1e6, 2)} M grâce à la marge, {fr(CH['gain_modele'] / 1e6, 2)} M grâce au modèle. "
       f"Environ {fr(SE['gain_mad_an_reference'] / 1e6, 1)} M MAD par an.",
       f"Les coûts unitaires sont supposés : divisés ou multipliés par 2 (11 scénarios), le gain reste ≥ {pc(SE['gain_pct_min'])}.")
src(13, "1,97 M MAD ; −33,6 %", "reports/metrics.json → gain_mad_test = 1 966 012, gain_pct_test = 0,3356")
src(13, "5,86 → 3,89 M MAD", "baseline.json → test.cout_mad = 5 857 726 ; metrics.json → test.cout_mad = 3 891 714")
src(13, "1,05 M (marge) ; 0,92 M (modèle)", "chiffres_calcules.json → gain_marge = 1 047 759, gain_modele = 918 253 (regle_ajustee_test.cout_mad = 4 809 967)")
src(13, "12,8 M MAD par an", "reports/sensibilite.json → gain_mad_an_reference = 12 779 078")
src(13, "11 scénarios ; ≥ 24,9 % ; ×2", "reports/sensibilite.csv (11 lignes, coûts ×0,5 et ×2) ; sensibilite.json → gain_pct_min = 0,2494")
notes(s, "0:35", "Le gain est réel et robuste : 1,97 M MAD en 8 semaines, quels que soient les coûts supposés.",
      "Voici la réponse au sujet, en dirhams. Avec la règle actuelle, les erreurs de commande coûtent 5,86 millions sur 8 "
      "semaines. Si l'on ajoute seulement une marge à la règle, on descend à 4,81 millions. Avec notre modèle et sa marge, "
      "3,89 millions. Gain total : 1,97 million, un tiers du coût, soit environ 12,8 millions par an. Comme nos coûts unitaires "
      "sont des hypothèses, nous les avons divisés et multipliés par deux, un par un puis ensemble : dans les 11 scénarios, le "
      "gain reste entre 25 et 51 %.",
      "Trois barres : la règle, la règle avec une marge, le modèle avec sa marge. Les montants en couleur sont les deux marches.",
      "Séparer la marge du modèle est une question d'honnêteté : une partie du gain viendrait d'une simple règle de commande, "
      "sans IA. Le modèle apporte 0,92 M de plus, soit 19 % de mieux que la règle ajustée. Le pire scénario (24,9 %) est celui "
      "où l'invendu sec coûte deux fois plus.",
      [("12,8 M par an, comment le calculez-vous ?",
        "1 966 012 MAD ÷ 8 semaines × 52 : une extrapolation qui suppose une année semblable à l'été 2017."),
       ("Le gain tient-il si l'enseigne a d'autres coûts ?",
        "Oui dans les 11 scénarios ; dans le pire, 24,9 %, et le modèle bat encore la règle ajustée de 18,9 %.")],
      "Passons à la mise en production, en commençant par le registre MLflow.")

# =================================================================== 14. Registre MLflow
s = nouvelle("Le registre MLflow désigne le modèle en service : l'alias champion")
ecran(s, "mlflow_registre.png", "Registre MLflow : modèle « ventes », 18 versions, alias champion ; ventes-flaml et ventes-h2o",
      "mlflow server --host 127.0.0.1 --port 5000 --workers 1 puis http://127.0.0.1:5000 > Model registry",
      "Le modèle « ventes » a 18 versions ; l'alias champion pointe sur la v18. FLAML et H2O sont enregistrés à part.",
      "L'API charge models:/ventes@champion. Promouvoir ou revenir en arrière, c'est déplacer l'alias, sans toucher au code.")
src(14, "18 versions ; v18 ; champion", "mlflow.db → model_versions (ventes : 18), registered_model_aliases (champion → 18) ; capture docs/captures/mlflow_registre.png")
notes(s, "0:40", "Le registre sépare l'entraînement du service : l'alias champion dit quel modèle l'API utilise.",
      "Voici le registre de MLflow. Notre modèle s'appelle ventes ; il a 18 versions, une par entraînement retenu, et l'alias "
      "champion pointe sur la version 18. Les deux AutoML, FLAML et H2O, sont enregistrés à part, pour garder la trace de la "
      "comparaison. L'API ne connaît pas de numéro de version : au démarrage, elle charge ventes arobase champion. Promouvoir "
      "un nouveau modèle, c'est déplacer cet alias. Revenir en arrière, c'est le remettre sur la version précédente, sans "
      "reconstruire l'image ni modifier le code.",
      "Première ligne : le modèle ventes, sa dernière version (18) et l'alias champion. Les deux lignes suivantes : les AutoML.",
      "Le flow du lundi utilise exactement ce mécanisme : il enregistre chaque candidat comme nouvelle version, et ne déplace "
      "l'alias que si le candidat coûte moins cher. Une version refusée, comme la v16, reste dans le registre pour l'audit.",
      [("Comment revenir en arrière ?",
        "Remettre l'alias champion sur la version précédente (TP3), puis redémarrer l'API ; ou « kubectl rollout undo » côté déploiement."),
       ("Pourquoi un alias plutôt qu'un numéro ?",
        "Le code reste identique d'une version à l'autre ; seul le registre change, et il garde l'historique.")],
      "Ce modèle est servi par une API.")

# =================================================================== 15. API
s = nouvelle("L'API répond en 16 ms et refuse tout ce qui est invalide")
graphe(s, "api_latence.png",
       "1 client : médiane 16,4 ms, p95 26,4 ms. 20 clients : 219,6 ms. 26 tests : 200, 401, 422, 429, magasin fermé → 0.",
       "À 20 clients, c'est l'attente qui domine, pas le calcul : largement assez pour des commandes hebdomadaires.")
src(15, "16 ms ; médiane et p95 : 16,4 / 26,4 ms (1 client) ; 219,6 ms (20 clients) ; 20 clients", "README.md, section latence (api/mesurer_latence.ps1 ; non stockées dans reports/)")
src(15, "26 tests ; 200, 401, 422, 429 ; magasin fermé → 0", "pytest api/tests/test_api.py relancé le 2026-12-17 : 26 passed")
notes(s, "0:45", "L'API suit les six étapes et la sécurité du TP10, et elle est testée automatiquement.",
      "Le modèle est servi par une API FastAPI. Elle charge le champion une seule fois au démarrage. Chaque demande est vérifiée : "
      "sans la bonne clé, code 401 ; un magasin 99 ou une promotion négative, code 422 ; trop de demandes par minute, code 429. "
      "Les échanges passent en HTTPS et le conteneur tourne sans droits administrateur. Chaque prévision est journalisée avec "
      "son identifiant, sa version et sa durée, jamais les données saisies. Elle répond en 16 millisecondes, et 26 tests "
      "automatiques vérifient tous ces cas.",
      "Barres de latence en millisecondes : médiane et p95, pour 1 client puis 20 clients simultanés.",
      "Avec 20 clients, la médiane monte à 220 ms : ce n'est pas le calcul (15 à 20 ms) mais l'attente, car le débit plafonne "
      "vers 92 requêtes par seconde. Passer à 2 processus n'a rien changé sur cette machine.",
      [("Où est stockée la clé d'API ?",
        "Dans .env, jamais versionné ; Docker la reçoit par --env-file, kind par un Secret."),
       ("Pourquoi ne pas journaliser les entrées ?",
        "Pour ne garder aucune donnée métier dans les journaux ; l'id_requete suffit à retrouver une demande.")],
      "Voyons comment le chef de rayon utilise cette API.")

# =================================================================== 16. Application
s = nouvelle("Le chef de rayon commande, même quand l'API tombe")
cartes = [("1. Commande conseillée", "Magasin, rayon, semaine, promo → prévision, règle des 4 semaines, version et référence.", VERT),
          ("2. Saisie invalide", "Magasin 99 : refusé par le formulaire, sans appeler l'API.", ROUGE),
          ("3. API arrêtée", "Après 5 s, message clair et dernière commande connue, avec sa date.", ORANGE)]
for i, (t_, d_, c_) in enumerate(cartes):
    x = 0.55 + i * 4.13
    boite(s, x, 1.6, 3.95, 0.85, t_, None, fond=c_)
    texte(s, x, 2.55, 3.95, 2.3, d_, 20, fond=FOND_C)
texte(s, 0.55, 5.15, 12.2, 1.6, [[("Traçabilité : ", {"gras": True}), ("la référence affichée se retrouve dans le journal de l'API.", {})],
                                 [("Historique : ", {"gras": True}), ("chaque commande conseillée est gardée pour la comparer aux ventes réelles.", {})]],
      20, puces=True)
src(16, "magasin 99 ; 5 s", "web/commandes/forms.py → magasin max_value = 54 (99 refusé) ; timeout=5 sur l'appel à l'API (CLAUDE.md, conventions TP11)")
notes(s, "1:30", "L'interface est simple, refuse les erreurs et reste utile quand l'API est en panne.",
      "Démonstration sur le site Django, celui du chef de rayon. Magasin 44, rayon DAIRY, semaine du 14 août, promotion 0 : le "
      "site conseille environ 11 000 unités, affiche la règle des 4 semaines à côté et la version du modèle. Si je laisse la "
      "promotion vide, l'API reprend celle de la semaine passée et la commande monte à 18 600. Maintenant, une erreur "
      "volontaire : magasin 99, le formulaire refuse sans appeler l'API. Puis j'arrête l'API : après 5 secondes, le site "
      "l'annonce et affiche la dernière commande connue, avec sa date.",
      "Trois cartes, dans l'ordre de la démonstration : cas normal, erreur de saisie, panne de l'API.",
      "L'effet de la promo est visible en direct : de 11 087 à 18 600 pour DAIRY, ce que confirme SHAP (la promo est la 6e "
      "contribution du cas). Copier la référence puis chercher dans « docker logs ventes-api » prouve la traçabilité de bout en "
      "bout. L'application mobile Flutter (option) affiche la même prévision.",
      [("Pourquoi la promo vide donne 180 ?",
        "Vide veut dire « même promotion que la semaine passée » ; 180 est le nombre d'articles en promotion du rayon sur 7 jours."),
       ("Le navigateur connaît-il la clé d'API ?",
        "Non : le site Django appelle l'API côté serveur, la clé reste dans .env.")],
      "Côté déploiement, que se passe-t-il si une mauvaise version part en production ?")

# =================================================================== 17. Docker + kind
s = nouvelle("Une mauvaise version se retire en une commande : rollout undo")
etapes_haut(s, [("Image Docker", GRIS), ("kind : v18", VERT), ("v16 déployée", ROUGE), ("rollout undo", VERT)])
chiffres_cles(s, [("2", "pods kind servent la v18"), ("v16", "déployée volontairement"),
                  ("1", "commande pour revenir à la v18")])
encadres(s, "2 pods servent la v18. On déploie la v16, refusée par le flow, puis rollout undo : retour à la v18.",
         "Aucune coupure : un pod neuf doit répondre à /health avant qu'un ancien s'arrête.", cote=False)
src(17, "2 pods ; v16 ; v18 ; 1 commande (rollout undo)", "api/k8s/deployment.yaml (replicas, sonde /health) ; api/k8s/demo_rollout.ps1 ; v16 refusée : reports/surveillance.csv")
notes(s, "0:45", "Le retour arrière est démontré au niveau du déploiement, sans coupure de service.",
      "L'API est construite en image Docker, ordonnée pour le cache : les dépendances d'abord, le code ensuite, donc une "
      "modification du code se reconstruit en quelques secondes. Elle tourne sans droits administrateur. Sur un cluster "
      "Kubernetes local, kind, deux copies de l'API servent la version 18. Je déploie volontairement la version 16, celle que "
      "le flow a refusée : l'API répond version 16. Une commande, rollout undo, et l'on revient à la 18. Un client interroge "
      "l'API chaque seconde pendant toute l'opération, sans erreur.",
      "Les 4 étapes en haut, l'erreur volontaire en rouge ; dessous, les chiffres clés de la démonstration.",
      "Deux niveaux de retour arrière existent : l'alias dans MLflow (le modèle) et rollout undo (le déploiement). Avec une "
      "sonde /health, Kubernetes n'envoie du trafic qu'aux pods prêts.",
      [("Pourquoi kind et pas un vrai cluster ?",
        "C'est l'outil du TP9 ; les mêmes fichiers YAML fonctionneraient sur un cluster managé."),
       ("Comment savez-vous quelle version tourne ?",
        "La route /v1/model-info renvoie la version ; elle est aussi dans chaque réponse de prévision.")],
      "Le modèle en service vieillit : comment le réentraîner ?")

# =================================================================== 18. Les 5 lundis
reel = [r for r in open(REP / "surveillance.csv", encoding="utf-8").read().splitlines()[1:] if "simul" not in r]
s = nouvelle(f"Chaque lundi, Prefect réentraîne : {len(reel)} cycles, 4 promotions, 1 refus")
graphe(s, "cycles_lundi.png",
       "Le 30/07, la v16 coûte plus cher que le champion : refusée. Le 13/08, la règle monte à 14,6 % d'erreur, le modèle reste à 8,5 %.",
       "Un candidat n'est promu que s'il coûte au plus le champion + 1 % : on ne change pas de modèle pour rien.")
src(18, "5 cycles ; 4 promotions ; 1 refus", "reports/surveillance.csv → 5 lignes réelles : 4 « promu », 1 « garde »")
src(18, "30/07 : v16 refusée ; 13/08 : règle 14,6 %, modèle 8,5 %", "reports/surveillance.csv → candidat 16, cout_candidat 3 718 661 > cout_champion 3 670 896 ; wmape_regle 0,1456, wmape 0,0846")
src(18, "+ 1 %", "params.yaml → surveillance.tolerance_promotion = 0,01")
notes(s, "1:00", "Le réentraînement hebdomadaire est automatisé et démontré : chaque lundi, le flow décide seul.",
      "Chaque lundi à 6 heures, Prefect lance notre flow. Nos données s'arrêtant en août 2017, nous avons rejoué 5 lundis en "
      "livrant une semaine de plus à chaque fois. Le flow mesure l'erreur du champion sur la semaine reçue, réentraîne avec "
      "dvc repro, puis compare le coût du candidat à celui du champion. Quatre fois, le candidat est moins cher : il est promu. "
      "Le 30 juillet, la version 16 coûte plus cher que la 15 en service : elle est refusée. Le flow a aussi tourné tout seul, "
      "un vrai lundi, le 14 décembre à 6 heures.",
      "Courbe verte : erreur du modèle en service chaque semaine ; grise : la règle. Sous chaque point, la décision du flow.",
      "Le 30 juillet est la seule semaine où le modèle fait pire que la règle : c'est aussi celle de l'alerte (slide suivante). "
      "Le 13 août, la règle s'effondre à 14,6 % alors que le modèle reste à 8,5 % : c'est la semaine où il rapporte le plus.",
      [("Pourquoi simuler les lundis ?",
        "Les données Kaggle s'arrêtent le 15 août 2017 ; chaque cycle livre une semaine réelle de plus, comme un lundi de production."),
       ("Que fait le flow si le candidat est pire ?",
        "Il garde le champion, enregistre le candidat sans alias et note la décision dans le journal de surveillance.")],
      "Comment avons-nous détecté la mauvaise semaine du 30 juillet ?")

# =================================================================== 19. Tableau de surveillance
sim = CH["derive_simulee"]
s = nouvelle("Le 30 juillet, l'alerte vient de la performance, pas de la dérive des données")
ecran(s, "tableau_surveillance.png", "Page /tableau-de-bord de l'API : une ligne par cycle, alertes en rouge (reports/surveillance.csv)",
      "API lancée (.\\demarrer.ps1) puis https://127.0.0.1:8001/tableau-de-bord",
      "30/07 : erreur 8,8 % contre 7,5 % pour la règle → alerte envoyée à Node-RED. "
      f"Dérive simulée : PSI {fr(sim['psi_promo_relative'], 2)}, erreur {pc(sim['wmape'])} → 3 alertes.",
      "Le PSI (0,17) restait sous le seuil de 0,2 : surveiller aussi l'erreur rattrape ce que le PSI seul aurait manqué.",
      cote=False)
src(19, "30/07 : 8,8 % contre 7,5 %", "reports/surveillance.csv → donnees_jusqu_au 2017-07-30 : wmape 0,0880, wmape_regle 0,0751")
src(19, "PSI 2,08 ; 13,5 % ; 3 alertes", "reports/surveillance.csv → ligne « derive simulee » : psi_promo_relative 2,0755, wmape 0,135, 3 alertes")
src(19, "PSI 0,17 ; seuil 0,2", "reports/surveillance.csv → psi_promo_relative 0,1694 ; params.yaml → surveillance.seuil_psi = 0,2")
notes(s, "1:00", "La surveillance combine dérive des données (PSI) et performance (erreur) ; le 30 juillet, c'est la performance qui a alerté.",
      "Voici le tableau de surveillance, servi par l'API : une ligne par lundi, les alertes en rouge. Chaque lundi, deux "
      "questions. Les données changent-elles ? Le PSI compare la répartition d'une variable à celle de l'année passée ; "
      "au-dessus de 0,2, c'est une dérive. Le modèle se trompe-t-il plus ? Au-delà de 10 % d'erreur, ou s'il fait pire que la "
      "règle, on alerte. Le 30 juillet, l'erreur est de 8,8 % contre 7,5 % pour la règle : alerte envoyée à Node-RED. Enfin, "
      "nous simulons une dérive : PSI à 2,08, erreur à 13,5 %, trois alertes.",
      "Une ligne par cycle, la plus récente en haut ; colonnes : erreur du modèle et de la règle, coûts, PSI maximal, alertes, décision.",
      "Le 30 juillet, un plan promotionnel inhabituel : le PSI de la promo relative monte à 0,17, zone « à surveiller » mais "
      "sous 0,2, et le modèle sous-prévoit (biais −6,6 %). Avec un seuil à 0,15, la dérive aurait été vue en même temps : "
      "réglage à discuter avec le métier.",
      [("Que fait-on après une alerte ?",
        "Le flow a déjà réentraîné ; si le candidat est meilleur il est promu, sinon on garde le champion et on analyse la variable en dérive."),
       ("Pourquoi le PSI sur la promo relative ?",
        "C'est la variable la plus instable : elle dépend des plans promotionnels, décidés par l'enseigne chaque semaine.")],
      "Reste la question du chef de rayon : pourquoi ce chiffre-là ?")

# =================================================================== 20. Explicabilite
s = nouvelle(f"Pourquoi {fr(e['prevision'], 0)} et pas {fr(e['regle'], 0)} pour DAIRY au magasin 44 ?")
graphe(s, "shap_cas.png",
       f"Le modèle prévoit {fr(e['prevision'], 0)}, la règle {fr(e['regle'], 0)} ; la vente réelle est de "
       f"{fr(e['ventes'], 0)}. Le modèle était plus proche.",
       "La moyenne des 4 semaines, élevée, tire vers le bas ; la semaine passée et l'an dernier tirent vers le haut. LIME confirme.")
src(20, "16 993 ; 18 082 ; 15 996 ; magasin 44", "reports/explicabilite.json → cas (prevision 16 993,3 ; regle_4_semaines 18 081,5 ; ventes_reelles 15 996)")
notes(s, "0:50", "Chaque prévision s'explique variable par variable, et l'explication est stable.",
      "Le chef de rayon peut demander pourquoi le modèle conseille 16 993 pots au lieu des 18 082 de la règle. SHAP répond, "
      "variable par variable. Le niveau élevé de la moyenne des 4 semaines tire la prévision vers le bas, comme la semaine S-4 ; "
      "les ventes de la semaine passée et celles de l'an dernier tirent vers le haut ; la promotion ajoute un peu. Au total, le "
      "modèle prévoit 6 % sous la moyenne, et la vente réelle, 15 996, lui donne raison. LIME, une seconde méthode, trouve la "
      "même variable principale. Tout est résumé dans MODEL_CARD.md, journalisée dans MLflow.",
      "Barres rouges : poussent la prévision vers le haut ; bleues : vers le bas. Les valeurs sont en log du ratio.",
      "En importance globale, les ventes de la semaine passée sont la première variable (26 % de l'importance SHAP). Aucune ne "
      "dépasse 60 % du gain (la première pèse 22,7 %) : le modèle ne repose pas sur une seule information. LIME donne la même "
      "règle principale sur 5 graines : l'explication n'est pas due au hasard.",
      [("Quelle différence entre SHAP et LIME ?",
        "SHAP répartit exactement la prévision entre les variables ; LIME approche le modèle autour d'un cas par un modèle simple."),
       ("Que contient la fiche modèle ?",
        "Usage prévu, données, algorithme, scores, limites et équité : MODEL_CARD.md, dans l'expérience MLflow « explicabilite ».")],
      "Le modèle est-il aussi bon pour tous les magasins ?")

# =================================================================== 21. Equite
eq = XA["equite"]
s = nouvelle("Le modèle bat la règle dans chaque type de magasin et de rayon")
graphe(s, "xai_equite.png",
       f"7 groupes sur 7 améliorés. Écart entre types de magasins : {fr(eq['type_magasin']['ecart_wmape_modele'] * 100, 2)} pts "
       f"(règle {fr(eq['type_magasin']['ecart_wmape_regle'] * 100, 2)}).",
       "Aucun groupe n'est sacrifié. Les magasins de type C restent les plus difficiles (10,3\u00a0%), pour le modèle comme pour la règle.")
src(21, "7 groupes ; 4,71 pts (règle 4,66)", "reports/explicabilite.json → equite.type_magasin (5 types) + perissable (2 groupes), groupes_ou_modele_pire_que_regle = [] ; ecart_wmape_modele, ecart_wmape_regle")
src(21, "type C 10,3 %", "reports/xai/equite_type_magasin.csv → C : modèle 0,1032")
notes(s, "0:30", "Le modèle ne sacrifie aucun groupe : il bat la règle partout, sans creuser les écarts.",
      "Nous avons vérifié l'équité avec Fairlearn, en calculant l'erreur par groupe : les cinq types de magasins, de A à E, et "
      "les rayons frais ou secs. Le modèle fait mieux que la règle dans les sept groupes. L'écart entre le meilleur et le pire "
      "type de magasin est de 4,71 points pour le modèle, contre 4,66 pour la règle : pratiquement le même. Entre frais et sec, "
      "il se réduit même, de 3,92 à 3,62 points.",
      "Pour chaque groupe, barre grise = règle, barre verte = modèle, avec sa valeur au-dessus.",
      "Ici l'équité concerne des magasins, pas des personnes : un modèle bon pour les grands magasins et mauvais pour les petits "
      "pénaliserait certaines zones. Les magasins de type C restent les plus difficiles : leurs ventes sont plus irrégulières.",
      [("L'écart entre types augmente légèrement : est-ce un problème ?",
        "+0,05 point seulement, et le modèle reste meilleur que la règle dans chaque type."),
       ("Pourquoi pas de revue humaine ?",
        "Le modèle ne décide rien sur des personnes, et le chef de rayon garde la main : le site conseille, il commande.")],
      "Pour conclure, revenons à notre question.")


# =================================================================== 22. Conclusion
s = nouvelle("Oui : 3 critères sur 3, et une chaîne qui se surveille seule", fond=VERT_F)
for i, (a_, b_) in enumerate([(f"✓ {pc(M['test']['wmape'], 2)}", "erreur, objectif 7,3 %"),
                              (f"✓ −{pc(M['gain_pct_test'])}", "de coût, objectif −10 %"),
                              (f"✓ {pc(M['test']['wmape_perissable'], 2)}", f"frais, règle {pc(B['test']['wmape_perissable'], 2)}")]):
    texte(s, 0.55 + i * 4.13, 1.6, 3.95, 1.75, [[(a_, {"taille": 32, "gras": True, "couleur": VERT, "police": "Cambria"})],
                                                [(b_, {"taille": 18, "couleur": GRIS})]], fond=BLANC, ancre=MSO_ANCHOR.MIDDLE)
texte(s, 0.55, 3.65, 6.0, 2.9, [[("Limites", {"gras": True, "couleur": VERT_C})],
                                "Coûts en MAD à valider avec l'enseigne",
                                "Prévision par rayon, pas par produit",
                                "881 lignes PRODUCE quasi nulles restantes"], 19, couleur=BLANC)
texte(s, 6.85, 3.65, 5.95, 2.9, [[("Perspectives", {"gras": True, "couleur": VERT_C})],
                                 "Comparer les commandes de l'historique aux ventes réelles",
                                 "Seuil de PSI à 0,15 à discuter",
                                 "Données récentes, puis maille produit"], 19, couleur=BLANC)
texte(s, 0.55, 6.3, 12.2, 0.62, "Merci. Place à vos questions.", 22, gras=True, couleur=BLANC, align=PP_ALIGN.CENTER)
src(21, "6,89 % ; −33,6 % ; 4,46 % contre 6,01 %", "metrics.json → test.wmape, gain_pct_test, test.wmape_perissable ; baseline.json → test.wmape_perissable")
src(21, "7,3 % ; −10 %", "params.yaml → validation")
src(21, "881 lignes PRODUCE quasi nulles", "chiffres_calcules.json → quasi_nuls_restants.lignes = 881 (toutes PRODUCE, 0,38 % de l'entraînement)")
src(21, "seuil de PSI 0,15", "README.md, section surveillance (réglage proposé, non appliqué)")
notes(s, "0:30 (puis 4:00 de questions)", "La réponse à la problématique est oui, chiffrée, et la chaîne MLOps la rend durable.",
      "Pour conclure : oui, un modèle commande mieux que la moyenne des 4 semaines. Les trois critères fixés au départ sont "
      "atteints : 6,89 % d'erreur, un tiers de coût en moins, et un net progrès sur les rayons frais. Mais surtout, ce modèle "
      "est versionné, servi, testé, surveillé et réentraîné chaque lundi. Nos limites : les coûts en dirhams sont des "
      "hypothèses à valider avec l'enseigne, nous prévoyons par rayon et non par produit, et quelques semaines mal enregistrées "
      "restent dans l'entraînement. Merci, nous sommes prêts pour vos questions.",
      "Les trois cartes répondent aux trois critères de la slide 3 ; dessous, les limites à gauche et les perspectives à droite.",
      "La perspective la plus utile est la boucle métier : l'historique des commandes conseillées du site Django permettra de "
      "mesurer le gain réel, et non simulé. Le passage au produit demanderait des données que Kaggle ne fournit pas (le détail "
      "par article et son prix).",
      [("Comment le chef de rayon sait-il quels produits commander ?",
        "Le modèle donne le volume du rayon ; la répartition entre produits reste celle qu'il fait aujourd'hui. Passer au produit "
        "est la perspective principale."),
       ("Avez-vous utilisé une IA ?",
        "Oui, un assistant de code, déclaré dans le README avec les étapes concernées ; chaque chiffre a été vérifié par une mesure."),
       ("Le projet respecte-t-il la loi 09-08 ?",
        "Aucune donnée personnelle : des ventes agrégées par magasin et par rayon ; les journaux de l'API ne gardent pas les entrées.")],
      "(Questions du jury. Détails utiles : 30 variables (src/variables.py), 30 runs MLflow, 49 tests automatiques.)")

# =================================================================== ecriture
prs.save(SORTIE)
print("ecrit", SORTIE)

# ------------------------------------------------------------------ NOTES_ORATEUR.md
md = ["# Notes de l'orateur — présentation v2", "",
      "Générées par `scripts/make_deck.py` (identiques aux notes du fichier PowerPoint).", ""]
for n in NOTES:
    md += [f"## Slide {n['slide']}", "", f"**⏱ Durée** : {n['duree']}", "", f"**🎯 Message clé** : {n['message']}", "",
           f"**🗣 Ce que je dis** ({len(n['dis'].split())} mots) :", "", f"> {n['dis']}", "",
           f"**📊 Comment lire la slide** : {n['lire']}", "", f"**💡 Interprétation** : {n['interp']}", "",
           "**❓ Questions probables du jury** :", ""]
    md += [f"- *{a}* → {b}" for a, b in n["questions"]]
    md += ["", f"**➡ Transition** : {n['transition']}", ""]
(DOCS / "NOTES_ORATEUR.md").write_text("\n".join(md), encoding="utf-8")

# ------------------------------------------------------------------ SOURCES_CHIFFRES.md
md = ["# Sources des chiffres — présentation v2", "",
      "Chaque chiffre affiché sur une slide, avec sa source. `chiffres_calcules.json` est produit par "
      "`scripts/figures_soutenance.py` à partir de `data/`, `reports/` et `models/model.pkl` (mêmes fonctions que le pipeline : "
      "`src/metriques.py`). Revérifications faites le 2026-12-17 :", "",
      "- WMAPE recalculé avec le modèle : validation 8,35 %, test 6,89 % (identiques à `reports/metrics.json`) ;",
      "- marges k recalculées sur la validation : 0 % et +17 % (identiques à `metrics.json`) ;",
      "- **correction** : le modèle a **30 variables** (`src/variables.py`, `n_features_in_ = 30`) ; le « 63 » de l'ancienne "
      "présentation et des fiches PDF est le nombre de feuilles par arbre (`num_leaves`) ;",
      "- **correction** : la croissance brute (+90 %) est faussée par des mois non enregistrés (PRODUCE, BEVERAGES) ; "
      "le chiffre affiché (+24 %) est mesuré sur 47 magasins et 17 rayons enregistrés en continu.", "",
      "| Slide | Chiffre | Source |", "|---|---|---|"]
md += [f"| {sl} | {c} | {so} |" for sl, c, so in SOURCES]
(DOCS / "SOURCES_CHIFFRES.md").write_text("\n".join(md) + "\n", encoding="utf-8")

# ------------------------------------------------------------------ CAPTURES_A_FAIRE.md
md = ["# Captures d'écran à faire — présentation v2", "",
      "Déposer chaque fichier dans `docs/captures/` avec exactement ce nom, puis relancer `python scripts/make_deck.py` : "
      "la capture remplace le cadre gris. Lancer d'abord tous les services avec `.\\demarrer.ps1` (racine du dépôt).", "",
      "| Slide | Fichier | État | Ce qu'il faut montrer | Commande pour lancer le service |", "|---|---|---|---|---|"]
md += [f"| {sl} | `{nom}` | {'fournie' if (CAPT / nom).exists() else '**à faire**'} | {quoi} | `{cmd}` |"
       for sl, nom, quoi, cmd in CAPTURES]
(DOCS / "CAPTURES_A_FAIRE.md").write_text("\n".join(md) + "\n", encoding="utf-8")

# ------------------------------------------------------------------ controle 1 : chaque nombre affiche a une source
IGNORES = {str(n) for n in range(1, 23)}       # numeros de slide, de bloc et d'etape
erreurs = []
for sl, morceaux in TEXTES.items():
    sources_sl = " ".join(c for s_, c, _ in SOURCES if s_ == sl)
    norm = lambda t: t.replace("\u202f", " ").replace("\u00a0", " ")
    for nb in re.findall(r"\d{1,3}(?: \d{3})+(?:,\d+)?|\d+(?:,\d+)?", norm(" | ".join(morceaux))):
        nb = nb.strip()
        if nb in IGNORES or re.fullmatch(r"(19|20)\d\d", nb) or nb in ("0",):
            continue
        if nb not in norm(sources_sl):
            erreurs.append((sl, nb))
# ------------------------------------------------------------------ controle 2 : debordements (polices reelles)
POL = {}


def police_pil(nom, gras, taille):
    cle = (nom, gras, taille)
    if cle not in POL:
        POL[cle] = ImageFont.truetype(str(Path("C:/Windows/Fonts") / POLICES[(nom, gras)]), int(taille * 10))
    return POL[cle]


debord = []
hauteurs = {}
TXT_CADRE = {}
for sl, brut, pol, taille, gras, largeur, haut, ident in CADRES:
    if brut is None:
        besoin = hauteurs.get(ident, 0)
        if besoin > haut * 72 + 1:
            debord.append((sl, round(besoin / 72, 2), round(haut, 2), TXT_CADRE.get(ident, "")[:40]))
        continue
    f = police_pil(pol, gras, taille)
    lignes_, cour = 1, ""
    for mot in brut.split(" "):
        essai = (cour + " " + mot).strip()
        if f.getlength(essai) / 10 > largeur * 72 and cour:
            lignes_, cour = lignes_ + 1, mot
        else:
            cour = essai
    hauteurs[ident] = hauteurs.get(ident, 0) + lignes_ * taille * 1.2 + 6
    TXT_CADRE.setdefault(ident, brut)
print(f"slides : {len(prs.slides)} ; notes : {len(NOTES)} ; captures : {len(CAPTURES)} ; sources : {len(SOURCES)}")
print("chiffres sans source :", erreurs or "aucun")
print("cadres qui debordent :", debord or "aucun")
mots = {n["slide"]: len(n["dis"].split()) for n in NOTES}
print("mots du « Ce que je dis » hors 60-120 :", {k: v for k, v in mots.items() if not 60 <= v <= 120 and k not in (22,)} or "aucun")
sys.exit(1 if (erreurs or debord) else 0)
