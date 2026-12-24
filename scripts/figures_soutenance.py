# Figures de la soutenance (presentation v2), tirees des vraies donnees et des rapports du pipeline.
# Usage (depuis la racine du depot, .venv active) :  python scripts/figures_soutenance.py
# Sorties : docs/figures/*.png et docs/figures/chiffres_calcules.json (chiffres derives, cites dans
# docs/SOURCES_CHIFFRES.md). Le script ne modifie rien dans data/, reports/ ni models/.
import json
import pickle
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))
from metriques import cout_mad, wmape  # noqa: E402  (meme calcul que le pipeline)
from variables import X  # noqa: E402

SORTIE = RACINE / "docs" / "figures"
SORTIE.mkdir(parents=True, exist_ok=True)
REP = RACINE / "reports"
RAW = RACINE / "data" / "raw"
P = yaml.safe_load(open(RACINE / "params.yaml", encoding="utf-8"))
COUT = P["cout"]
CH = {}                                    # chiffres calcules -> chiffres_calcules.json

# Palette (identique au deck)
VERT, VERT_F, VERT_C, GRIS, ORANGE, ROUGE, BLEU = "#2E7D4F", "#1F4D33", "#8DBF5A", "#7A8A80", "#E07A2F", "#C0392B", "#3D7EA6"
plt.rcParams.update({"font.family": "Calibri", "font.size": 15, "axes.titlesize": 17, "axes.labelsize": 15,
                     "xtick.labelsize": 13, "ytick.labelsize": 13, "legend.fontsize": 13,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#555555",
                     "axes.titleweight": "bold", "axes.titlecolor": VERT_F, "figure.dpi": 100})


def fr(x, d=1):
    """Nombre au format francais : 6,89 ; 1 966 012."""
    x = x + (1e-9 if x >= 0 else -1e-9)
    s = f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
    return s


def sauver(fig, nom):
    fig.tight_layout()
    fig.savefig(SORTIE / nom, dpi=200, facecolor="white")
    plt.close(fig)
    print("figure", nom)


def lire(nom):
    return json.load(open(REP / nom, encoding="utf-8"))


M, B, FL, H2 = lire("metrics.json"), lire("baseline.json"), lire("flaml.json"), lire("h2o.json")

# ------------------------------------------------------------------ 1. Donnees brutes
print("lecture de train.csv (colonnes utiles seulement)...")
tr = pd.read_csv(RAW / "train.csv", usecols=["date", "store_nbr", "family", "sales", "onpromotion"],
                 parse_dates=["date"], dtype={"store_nbr": "int16", "family": "category"})
fichiers = {}
for nom, col in [("train.csv", "date"), ("stores.csv", None), ("holidays_events.csv", "date"),
                 ("oil.csv", "date"), ("transactions.csv", "date")]:
    df = tr if nom == "train.csv" else pd.read_csv(RAW / nom)
    info = {"lignes": int(len(df))}
    if col:
        d = pd.to_datetime(df[col])
        info.update(du=str(d.min().date()), au=str(d.max().date()))
    fichiers[nom] = info
CH["fichiers"] = fichiers

# Piege 1 : magasin 18 (ventes quotidiennes, 2016)
m18 = tr[(tr.store_nbr == 18) & (tr.date >= "2016-03-01") & (tr.date <= "2017-03-31")].groupby("date")["sales"].sum()
ferm = m18[(m18.index >= "2016-08-15") & (m18.index <= "2016-12-02")]
CH["magasin18"] = {"jours_a_zero_aout_dec_2016": int((ferm == 0).sum()), "jours_periode": int(len(ferm)),
                   "debut": "2016-08-15", "fin": "2016-12-02"}
fig, ax = plt.subplots(figsize=(6.2, 4.0))
ax.plot(m18.index, m18.values / 1000, color=VERT, lw=1.2)
ax.axvspan(pd.Timestamp("2016-08-15"), pd.Timestamp("2016-12-02"), color=ROUGE, alpha=0.12)
ax.text(pd.Timestamp("2016-10-08"), m18.max() / 1000 * 0.55, "fermé\n15 août – 2 déc.", ha="center",
        color=ROUGE, fontsize=15, fontweight="bold")
ax.set_title("Magasin 18 : ventes par jour")
ax.set_ylabel("milliers d'unités")
ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%m/%y"))
sauver(fig, "piege_magasin18.png")

# Piege 2 : PRODUCE non enregistre (2013, puis des mois entiers en 2014-2015)
pw = tr[tr.family == "PRODUCE"].set_index("date")["sales"].resample("W-SUN").sum()["2013-01":"2015-12"]
pm = tr[tr.family == "PRODUCE"].set_index("date")["sales"].resample("MS").sum()["2014-04":"2017-07"]
trous = pm[pm < 0.05 * pm.median()]
CH["produce"] = {"part_zero_2013_magasins_ouverts": round(float(lire("exploration.json")["produce_2013_part_zero_jours_ouverts"]), 4),
                 "mois_quasi_nuls_periode_etude": [str(m.date())[:7] for m in trous.index],
                 "nb_mois_quasi_nuls": int(trous.size)}
fig, ax = plt.subplots(figsize=(6.2, 4.0))
ax.plot(pw.index, pw.values / 1e6, color=ORANGE, lw=1.6)
ax.fill_between(pw.index, 0, pw.max() / 1e6 * 1.05, where=(pw.values < 0.05 * pw.quantile(0.9)), color=ROUGE, alpha=0.12, step="mid")
ax.set_title("PRODUCE : ventes nationales par semaine")
ax.set_ylabel("millions d'unités")
ax.text(pd.Timestamp("2013-07-01"), pw.max() / 1e6 * 0.45, f"quasi nul :\n2013 entière\n+ {CH['produce']['nb_mois_quasi_nuls']} mois\nen 2014-2015",
        ha="center", color=ROUGE, fontsize=14, fontweight="bold")
ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%m/%y"))
sauver(fig, "piege_produce_2013.png")

# Piege 3 : promotions absentes avant avril 2014
promo_mois = tr.set_index("date")["onpromotion"].resample("MS").sum()["2013-01":"2015-06"]
CH["promo_avant_2014_04"] = int(tr.loc[tr.date < "2014-04-01", "onpromotion"].sum())
fig, ax = plt.subplots(figsize=(6.2, 4.0))
ax.bar(promo_mois.index, promo_mois.values / 1000, width=25,
       color=[ROUGE if d < pd.Timestamp("2014-04-01") else VERT for d in promo_mois.index])
ax.axvline(pd.Timestamp("2014-04-01"), color=ROUGE, ls="--", lw=1.5)
ax.text(pd.Timestamp("2013-08-15"), promo_mois.max() / 1000 * 0.6, "0 article\nen promo\navant 04/2014",
        ha="center", color=ROUGE, fontsize=15, fontweight="bold")
ax.set_title("Articles en promotion par mois")
ax.set_ylabel("milliers (articles × jours)")
ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%m/%y"))
sauver(fig, "piege_promo_2014.png")
del tr

# ------------------------------------------------------------------ 2. Exploration (donnees hebdomadaires)
pr = pd.read_parquet(RACINE / "data" / "prepared" / "ventes_hebdo.parquet")
mens = pr.assign(m=pr.semaine.dt.to_period("M")).groupby(["rayon", "m"])["ventes"].sum().unstack(0)
mens = mens.iloc[1:-1]                     # 1er et dernier mois incomplets
rayons_stables = [r for r in mens.columns if (mens[r] >= 0.6 * mens[r].median()).all()]
mag_debut = pr.loc[pr.semaine == pr.semaine.min(), "magasin"].unique()
stable = pr[pr.rayon.isin(rayons_stables) & pr.magasin.isin(mag_debut)]
tot = stable.groupby("semaine")["ventes"].sum()
deb, fin = tot.iloc[:13].mean(), tot.iloc[-13:].mean()
CH["perimetre_croissance"] = {"rayons": len(rayons_stables), "rayons_exclus": sorted(set(mens.columns) - set(rayons_stables)),
                              "magasins": int(len(mag_debut))}
CH["ventes_hebdo"] = {"moy_13_premieres_semaines": round(float(deb)), "moy_13_dernieres_semaines": round(float(fin)),
                      "croissance": round(float(fin / deb - 1), 4), "semaines": int(tot.size),
                      "lignes": int(len(pr)), "series": int(pr.groupby(["magasin", "rayon"]).ngroups)}
fig, ax = plt.subplots(figsize=(7.6, 4.2))
ax.plot(tot.index, tot.values / 1e6, color=VERT, lw=1.8)
ax.axvspan(pd.Timestamp("2017-04-24"), pd.Timestamp("2017-06-18"), color=BLEU, alpha=0.15)
ax.axvspan(pd.Timestamp("2017-06-19"), pd.Timestamp("2017-08-13"), color=ORANGE, alpha=0.2)
ax.set_title(f"Ventes par semaine ({len(mag_debut)} magasins, {len(rayons_stables)} rayons sans trou)")
ax.set_ylabel("millions d'unités")
ax.text(pd.Timestamp("2014-06-01"), tot.max() / 1e6 * 0.97, f"+{fr(CH['ventes_hebdo']['croissance'] * 100, 0)} % en 3 ans",
        fontsize=16, color=VERT_F, fontweight="bold")
ax.xaxis.set_major_locator(matplotlib.dates.YearLocator())
ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%Y"))
ax.text(pd.Timestamp("2017-05-21"), tot.min() / 1e6, "val.", fontsize=11, color=BLEU, ha="center")
ax.text(pd.Timestamp("2017-07-16"), tot.min() / 1e6, "test", fontsize=11, color=ORANGE, ha="center")
sauver(fig, "exploration_ventes_hebdo.png")

med = pr.groupby(["magasin", "rayon"])["ventes"].transform("median")
qn = pr[(pr.ventes < 0.01 * med) & (pr.ventes > 0) & (pr.jeu == "train")]
CH["quasi_nuls_restants"] = {"lignes": int(len(qn)), "dont_produce": int((qn.rayon == "PRODUCE").sum()),
                             "part_lignes_train": round(float(len(qn) / (pr.jeu == "train").sum()), 4)}
part = pr.groupby("rayon")["ventes"].sum().sort_values(ascending=False) / pr["ventes"].sum()
CH["part_rayons"] = {k: round(float(v), 4) for k, v in part.head(5).items()}
CH["part_top3"] = round(float(part.head(3).sum()), 4)
CH["top3"] = list(part.head(3).index)
top = part.head(8)[::-1]
fig, ax = plt.subplots(figsize=(6.4, 4.6))
couleurs = [VERT if i >= len(top) - 3 else GRIS for i in range(len(top))]
ax.barh(top.index, top.values * 100, color=couleurs)
for i, v in enumerate(top.values):
    ax.text(v * 100 + 0.5, i, f"{fr(v * 100, 1)} %", va="center", fontsize=13)
ax.set_title(f"Part des ventes : 3 rayons = {fr(CH['part_top3'] * 100, 0)} %")
ax.set_xlabel("% des unités vendues (2014-2017)")
ax.set_xlim(0, top.max() * 100 * 1.25)
sauver(fig, "exploration_part_rayons.png")

fe = pd.read_parquet(RACINE / "data" / "features" / "features.parquet")
fe["ratio"] = fe["ventes"] / (fe["moy_4s"].fillna(fe["moy_13s"]).fillna(0).clip(lower=0) + 1)
ok = fe[fe.promo_relative.notna() & np.isfinite(fe.promo_relative) & (fe.moy_4s > 20)]
bornes = [0, 0.5, 0.9, 1.1, 1.5, 2, 3, np.inf]
noms = ["< 0,5", "0,5-0,9", "0,9-1,1", "1,1-1,5", "1,5-2", "2-3", "> 3"]
ok = ok.assign(classe=pd.cut(ok.promo_relative, bornes, labels=noms, right=False))
eff = ok.groupby("classe", observed=True)["ratio"].median()
CH["effet_promo"] = {k: round(float(v), 3) for k, v in eff.items()}
fig, ax = plt.subplots(figsize=(6.4, 4.6))
ax.bar(range(len(eff)), eff.values, color=[GRIS if v < 1.02 else VERT for v in eff.values])
ax.axhline(1, color="#333333", lw=1, ls="--")
for i, v in enumerate(eff.values):
    ax.text(i, v + 0.01, fr(v, 2), ha="center", fontsize=13)
ax.set_xticks(range(len(eff)), eff.index, rotation=0)
ax.set_title("Plus de promo que d'habitude = plus de ventes")
ax.set_xlabel("promo de la semaine ÷ promo habituelle")
ax.set_ylabel("ventes ÷ moyenne 4 sem. (médiane)")
ax.set_ylim(eff.min() * 0.85, eff.max() * 1.08)
sauver(fig, "exploration_effet_promo.png")

# ------------------------------------------------------------------ 3. Ratio : pourquoi une cible relative
tr_ = fe[fe.jeu == "train"]
fig, axs = plt.subplots(1, 2, figsize=(9.4, 3.9))
v = tr_.ventes[tr_.ventes > 0]
axs[0].hist(np.log10(v), bins=60, color=GRIS)
axs[0].set_title(f"Ventes brutes : de {fr(v.min(), 0)} à {fr(v.max(), 0)}")
axs[0].set_xticks([0, 1, 2, 3, 4, 5], ["1", "10", "100", "1 000", "10 000", "100 000"])
axs[0].set_xlabel("unités par semaine (échelle log)")
r = tr_.ratio[(tr_.ratio > 0) & (tr_.ratio < 3)]
axs[1].hist(r, bins=60, color=VERT)
axs[1].axvline(1, color=VERT_F, ls="--")
axs[1].set_title("Cible ratio : autour de 1")
axs[1].set_xlabel("ventes ÷ moyenne des 4 semaines")
q = tr_.ratio.quantile([0.1, 0.9])
CH["ratio_train"] = {"p10": round(float(q.iloc[0]), 2), "p90": round(float(q.iloc[1]), 2),
                     "ventes_min_pos": float(v.min()), "ventes_max": float(tr_.ventes.max())}
sauver(fig, "modele_ratio.png")

# ------------------------------------------------------------------ 4. Marge k (validation) + exemple chiffre
modele = pickle.load(open(RACINE / "models" / "model.pkl", "rb"))
va = fe[fe.jeu == "validation"].copy()
va["prevision"] = modele.predict(X(va))
y, p, per = va.ventes.to_numpy(), va.prevision.to_numpy(), va.perissable.to_numpy().astype(bool)
grille = np.round(np.arange(-0.2, 0.5001, 0.01), 2)
courbes = {}
for nom, m in [("perissable", per), ("non_perissable", ~per)]:
    courbes[nom] = [cout_mad(y[m], p[m] * (1 + k), per[m], COUT) / 1e6 for k in grille]
k_opt = {n: float(grille[int(np.argmin(c))]) for n, c in courbes.items()}
CH["k_validation"] = k_opt
CH["wmape_validation_recalcule"] = round(wmape(y, p), 4)
fig, ax = plt.subplots(figsize=(6.6, 4.4))
ax.plot(grille * 100, courbes["perissable"], color=VERT, lw=2.4, label="rayons frais")
ax.plot(grille * 100, courbes["non_perissable"], color=ORANGE, lw=2.4, label="autres rayons")
for nom, coul in [("perissable", VERT), ("non_perissable", ORANGE)]:
    i = int(np.argmin(courbes[nom]))
    ax.scatter([grille[i] * 100], [courbes[nom][i]], color=coul, s=70, zorder=3)
    ax.annotate(f"k = {'+' if grille[i] > 0 else ''}{fr(grille[i] * 100, 0)} %", (grille[i] * 100, courbes[nom][i]),
                xytext=(0, 22), textcoords="offset points", ha="center", color=coul, fontsize=15, fontweight="bold")
ax.set_xlabel("marge k ajoutée à la prévision (%)")
ax.set_ylabel("coût sur la validation (M MAD)")
ax.set_title("La marge qui coûte le moins, par groupe")
ax.legend(frameon=False, loc="upper center")
sauver(fig, "modele_marge_k.png")

te = fe[fe.jeu == "test"].copy()
te["prevision"] = modele.predict(X(te))
cas = te[(te.magasin == 44) & (te.rayon == "DAIRY") & (te.semaine == "2017-08-07")].iloc[0]
c_reg = cout_mad(np.array([cas.ventes]), np.array([cas.moy_4s]), np.array([True]), COUT)
c_mod = cout_mad(np.array([cas.ventes]), np.array([cas.prevision * (1 + M["k_commande"]["perissable"])]), np.array([True]), COUT)
CH["exemple"] = {"magasin": 44, "rayon": "DAIRY", "semaine": "2017-08-07", "ventes": float(cas.ventes),
                 "regle": round(float(cas.moy_4s), 1), "prevision": round(float(cas.prevision), 1),
                 "ecart_regle": round(float(cas.moy_4s - cas.ventes), 1),
                 "ecart_modele": round(float(cas.prevision - cas.ventes), 1),
                 "cout_regle_mad": round(c_reg), "cout_modele_mad": round(c_mod)}
CH["wmape_test_recalcule"] = round(wmape(te.ventes.to_numpy(), te.prevision.to_numpy()), 4)

# ------------------------------------------------------------------ 5. Comparaison des modeles
mods = ["Règle\n4 semaines", "FLAML", "H2O (DRF)", "LightGBM\nratio"]
wm = [B["test"]["wmape"], FL["test"]["wmape"], H2["test"]["wmape"], M["test"]["wmape"]]
co = [B["test"]["cout_mad"], FL["test"]["cout_mad"], H2["test"]["cout_mad"], M["test"]["cout_mad"]]
col = [GRIS, ROUGE, ORANGE, VERT]
fig, axs = plt.subplots(1, 2, figsize=(10.4, 4.3))
axs[0].bar(mods, np.array(wm) * 100, color=col)
axs[0].axhline(P["validation"]["seuil_wmape"] * 100, color=VERT_F, ls="--", lw=1.6)
axs[0].text(3.48, P["validation"]["seuil_wmape"] * 100 + 1.6, "seuil 7,3 %", ha="right", color=VERT_F, fontsize=13,
            fontweight="bold", bbox=dict(facecolor="white", edgecolor="none", pad=1))
for i, v_ in enumerate(wm):
    y_ = v_ * 100 - 0.7 if abs(v_ * 100 - 0.7 - 7.3) > 0.4 else 7.3 - 0.8      # jamais sur la ligne du seuil
    axs[0].text(i, y_, f"{fr(v_ * 100, 2)} %", ha="center", fontsize=14, fontweight="bold", color="white")
axs[0].set_title("Erreur WMAPE (test)")
axs[0].set_ylim(0, 10.5)
axs[1].bar(mods, np.array(co) / 1e6, color=col)
for i, v_ in enumerate(co):
    axs[1].text(i, v_ / 1e6 + 0.08, f"{fr(v_ / 1e6, 2)} M", ha="center", fontsize=14, fontweight="bold")
axs[1].set_title("Coût des commandes (test, M MAD)")
axs[1].set_ylim(0, 6.8)
sauver(fig, "comparaison_modeles.png")

# ------------------------------------------------------------------ 6. Resultats globaux
grp = ["Tous les\nrayons", "Rayons\nfrais", "Autres\nrayons"]
mo = [M["test"]["wmape"], M["test"]["wmape_perissable"], M["test"]["wmape_non_perissable"]]
re = [B["test"]["wmape"], B["test"]["wmape_perissable"], B["test"]["wmape_non_perissable"]]
CH["reduction_erreur"] = round(1 - M["test"]["wmape"] / B["test"]["wmape"], 4)
CH["reduction_erreur_frais"] = round(1 - M["test"]["wmape_perissable"] / B["test"]["wmape_perissable"], 4)
x = np.arange(3)
fig, ax = plt.subplots(figsize=(6.6, 4.4))
ax.bar(x - 0.2, np.array(re) * 100, 0.38, color=GRIS, label="règle 4 semaines")
ax.bar(x + 0.2, np.array(mo) * 100, 0.38, color=VERT, label="modèle")
for i in range(3):
    ax.text(x[i] - 0.2, re[i] * 100 + 0.15, fr(re[i] * 100, 2), ha="center", fontsize=13)
    ax.text(x[i] + 0.2, mo[i] * 100 + 0.15, fr(mo[i] * 100, 2), ha="center", fontsize=13, fontweight="bold", color=VERT_F)
ax.set_xticks(x, grp)
ax.set_ylabel("WMAPE test (%)")
ax.set_ylim(0, 11.5)
ax.legend(frameon=False, loc="upper left")
ax.set_title("Erreur par groupe de rayons")
sauver(fig, "resultats_globaux.png")

ev = pd.read_csv(REP / "evaluate_par_rayon.csv").set_index("rayon")
bl = pd.read_csv(REP / "baseline_par_rayon.csv").set_index("rayon")
d = (bl.wmape - ev.wmape).dropna().sort_values()
CH["rayons_compares"] = int(d.size)
CH["rayons_modele_meilleur"] = int((d > 0).sum())
CH["rayons_modele_pire"] = {k: {"modele": round(float(ev.wmape[k]), 4), "regle": round(float(bl.wmape[k]), 4),
                                "ventes": float(ev.ventes[k])} for k in d[d <= 0].index}
fig, ax = plt.subplots(figsize=(6.2, 6.6))
BORNE = -12                                # BOOKS (67 unites vendues) ecraserait l'echelle : barre bornee + annotation
ax.barh(d.index, np.maximum(d.values * 100, BORNE), color=[ROUGE if v_ <= 0 else VERT for v_ in d.values])
for i, (k, v_) in enumerate(d.items()):
    if v_ * 100 < BORNE:
        ax.text(0.6, i, f"{k} : {fr(v_ * 100, 0)} pts ({fr(ev.ventes[k], 0)} unités vendues)", va="center",
                fontsize=10, color=ROUGE, fontweight="bold")
ax.set_xlim(BORNE, max(d.values * 100) * 1.1)
ax.axvline(0, color="#333333", lw=1)
ax.set_xlabel("points de WMAPE gagnés par le modèle")
ax.set_title(f"Meilleur que la règle dans {CH['rayons_modele_meilleur']} rayons sur {CH['rayons_compares']}")
ax.tick_params(axis="y", labelsize=10)
sauver(fig, "resultats_par_rayon.png")

# ------------------------------------------------------------------ 7. Gain en MAD et sensibilite
s = pd.read_csv(REP / "sensibilite.csv")
fig, axs = plt.subplots(1, 2, figsize=(11.0, 4.5), gridspec_kw={"width_ratios": [1, 1.25]})
etapes = [("Règle\nactuelle", B["test"]["cout_mad"]), ("Marge k\nseule", M["regle_ajustee_test"]["cout_mad"]),
          ("Modèle\n+ marge k", M["test"]["cout_mad"])]
CH["gain_marge"] = B["test"]["cout_mad"] - M["regle_ajustee_test"]["cout_mad"]
CH["gain_modele"] = M["regle_ajustee_test"]["cout_mad"] - M["test"]["cout_mad"]
vals = [e[1] / 1e6 for e in etapes]
axs[0].bar([e[0] for e in etapes], vals, color=[GRIS, BLEU, VERT])
for i, v_ in enumerate(vals):
    axs[0].text(i, v_ + 0.08, f"{fr(v_, 2)} M", ha="center", fontsize=14, fontweight="bold")
axs[0].text(0.5, vals[0] + 0.55, f"−{fr(CH['gain_marge'] / 1e6, 2)} M", ha="center", color=BLEU, fontsize=14, fontweight="bold")
axs[0].text(1.5, vals[1] + 0.55, f"−{fr(CH['gain_modele'] / 1e6, 2)} M", ha="center", color=VERT, fontsize=14, fontweight="bold")
axs[0].set_ylim(0, 7.2)
axs[0].set_title("Coût sur 8 semaines de test (M MAD)")
noms_s = {"reference (cadrage)": "Référence", "rupture x0.5": "Rupture ×0,5", "rupture x2": "Rupture ×2",
          "invendu_perissable x0.5": "Invendu frais ×0,5", "invendu_perissable x2": "Invendu frais ×2",
          "invendu_non_perissable x0.5": "Invendu sec ×0,5", "invendu_non_perissable x2": "Invendu sec ×2",
          "tous les couts x0,5": "Tous ×0,5", "tous les couts x2": "Tous ×2",
          "rupture x0,5, invendus x2": "Rupture ×0,5, inv. ×2", "rupture x2, invendus x0,5": "Rupture ×2, inv. ×0,5"}
ss = s.assign(nom=s.scenario.map(noms_s)).sort_values("gain_pct")
axs[1].barh(ss.nom, ss.gain_pct * 100, color=[VERT_F if n == "Référence" else VERT for n in ss.nom])
for i, v_ in enumerate(ss.gain_pct):
    axs[1].text(v_ * 100 + 0.6, i, f"{fr(v_ * 100, 1)} %", va="center", fontsize=12)
axs[1].axvline(P["validation"]["gain_cout_min"] * 100, color=ROUGE, ls="--", lw=1.4)
axs[1].text(P["validation"]["gain_cout_min"] * 100 + 0.5, len(ss) - 0.45, "critère 10 %", color=ROUGE, fontsize=12)
axs[1].set_xlim(0, 62)
axs[1].set_title("Gain selon les coûts supposés (%)")
axs[1].tick_params(axis="y", labelsize=12)
sauver(fig, "gain_sensibilite.png")

# ------------------------------------------------------------------ 8. Latence (chiffres du README, mesures par api/mesurer_latence.ps1)
lat = {"1 client": (16.4, 26.4), "20 clients": (219.6, 264.4)}
fig, ax = plt.subplots(figsize=(5.6, 4.0))
xs = np.arange(2)
ax.bar(xs - 0.2, [v_[0] for v_ in lat.values()], 0.38, color=VERT, label="médiane")
ax.bar(xs + 0.2, [v_[1] for v_ in lat.values()], 0.38, color=VERT_C, label="p95")
for i, v_ in enumerate(lat.values()):
    ax.text(i - 0.2, v_[0] + 5, fr(v_[0], 1), ha="center", fontsize=13, fontweight="bold")
    ax.text(i + 0.2, v_[1] + 5, fr(v_[1], 1), ha="center", fontsize=13)
ax.set_xticks(xs, list(lat.keys()))
ax.set_ylabel("ms par requête /v1/predict")
ax.set_title("Latence (1 processus)")
ax.legend(frameon=False, loc="upper left")
ax.set_ylim(0, 320)
sauver(fig, "api_latence.png")

# ------------------------------------------------------------------ 9. Surveillance (5 cycles + derive simulee)
sv = pd.read_csv(REP / "surveillance.csv")
reel = sv[~sv.donnees_fin.str.contains("simul")].reset_index(drop=True)
simu = sv[sv.donnees_fin.str.contains("simul")].iloc[0]
etq = ["16/07", "23/07", "30/07", "06/08", "13/08"]
dec = {"promu": "promu", "garde": "refusé"}
fig, ax = plt.subplots(figsize=(7.4, 4.3))
ax.plot(etq, reel.wmape_regle * 100, "o-", color=GRIS, lw=2, label="règle 4 semaines")
ax.plot(etq, reel.wmape * 100, "o-", color=VERT, lw=2.6, label="champion en service")
for i, rw in reel.iterrows():
    txt = f"v{int(rw.candidat)} {dec.get(rw.decision, rw.decision)}"
    ax.annotate(txt, (i, rw.wmape * 100), xytext=(58, 22) if rw.decision == "garde" else (0, -24),
                textcoords="offset points", ha="center", fontsize=12,
                color=ROUGE if rw.decision == "garde" else VERT_F, fontweight="bold")
ax.annotate("alerte : pire\nque la règle", (2, reel.wmape[2] * 100), xytext=(2, 12.6), ha="center", color=ROUGE,
            fontsize=13, fontweight="bold", arrowprops=dict(arrowstyle="->", color=ROUGE))
ax.set_ylabel("WMAPE de la semaine (%)")
ax.set_xlabel("ventes reçues jusqu'au (2017)")
ax.set_ylim(4, 15.5)
ax.legend(frameon=False, loc="upper left")
ax.set_title("5 lundis rejoués par le flow Prefect")
sauver(fig, "cycles_lundi.png")

fig, axs = plt.subplots(1, 2, figsize=(10.6, 4.2))
etq2 = etq + ["simulée"]
psi = list(reel.psi_promo_relative) + [simu.psi_promo_relative]
axs[0].bar(etq2, psi, color=[ORANGE if 0.1 <= v_ < 0.2 else (ROUGE if v_ >= 0.2 else VERT) for v_ in psi])
axs[0].axhline(0.2, color=ROUGE, ls="--", lw=1.4)
axs[0].axhline(0.1, color=ORANGE, ls=":", lw=1.4)
axs[0].set_yscale("symlog", linthresh=0.3)
axs[0].set_yticks([0, 0.1, 0.2, 0.3, 1, 2], ["0", "0,1", "0,2", "0,3", "1", "2"])
for i, v_ in enumerate(psi):
    axs[0].text(i, v_ * 1.08 + 0.005, fr(v_, 3 if v_ < 1 else 2), ha="center", fontsize=12, fontweight="bold")
axs[0].set_title("PSI de la promo relative")
axs[0].text(-0.4, 0.21, "alerte 0,2", color=ROUGE, fontsize=12)
w = list(reel.wmape) + [simu.wmape]
axs[1].bar(etq2, np.array(w) * 100, color=[ROUGE if (v_ > 0.10 or i == 2) else VERT for i, v_ in enumerate(w)])
axs[1].axhline(10, color=ROUGE, ls="--", lw=1.4)
axs[1].text(-0.4, 10.3, "alerte 10 %", color=ROUGE, fontsize=12)
for i, v_ in enumerate(w):
    axs[1].text(i, v_ * 100 + 0.25, fr(v_ * 100, 1), ha="center", fontsize=12, fontweight="bold")
axs[1].set_ylim(0, 15.5)
axs[1].set_title("WMAPE du champion (%)")
sauver(fig, "surveillance_psi_wmape.png")
CH["derive_simulee"] = {"psi_promo": float(simu.psi_promo), "psi_promo_relative": float(simu.psi_promo_relative),
                        "wmape": float(simu.wmape)}

# ------------------------------------------------------------------ 10. LIME et equite
E = lire("explicabilite.json")
lime = pd.Series(E["lime"]["regles_graine0_5000"]).sort_values()
fig, ax = plt.subplots(figsize=(6.4, 4.0))
ax.barh([k.replace(" > ", " > ") for k in lime.index], lime.values, color=[ROUGE if v_ < 0 else VERT for v_ in lime.values])
ax.axvline(0, color="#333333", lw=1)
ax.set_title("LIME : règles locales (unités)")
ax.tick_params(axis="y", labelsize=12)
sauver(fig, "xai_lime.png")

eq = pd.read_csv(REP / "xai" / "equite_type_magasin.csv", header=[0, 1], index_col=0).dropna()
ep = pd.read_csv(REP / "xai" / "equite_perissable.csv", header=[0, 1], index_col=0).dropna()
grp_e = [f"Type {t}" for t in eq.index] + ["Frais", "Autres"]
mod_e = list(eq[("modele", "wmape")]) + [ep.loc["perissable", ("modele", "wmape")], ep.loc["non perissable", ("modele", "wmape")]]
reg_e = list(eq[("regle", "wmape")]) + [ep.loc["perissable", ("regle", "wmape")], ep.loc["non perissable", ("regle", "wmape")]]
x = np.arange(len(grp_e))
fig, ax = plt.subplots(figsize=(7.6, 4.2))
ax.bar(x - 0.2, np.array(reg_e) * 100, 0.38, color=GRIS, label="règle")
ax.bar(x + 0.2, np.array(mod_e) * 100, 0.38, color=VERT, label="modèle")
for i in range(len(x)):
    ax.text(x[i] + 0.2, mod_e[i] * 100 + 0.2, fr(mod_e[i] * 100, 1), ha="center", fontsize=12, fontweight="bold", color=VERT_F)
ax.set_xticks(x, grp_e)
ax.set_ylabel("WMAPE test (%)")
ax.set_ylim(0, 13.5)
ax.legend(frameon=False, loc="upper left", ncol=2)
ax.set_title("Erreur par groupe (Fairlearn MetricFrame)")
sauver(fig, "xai_equite.png")

# ------------------------------------------------------------------ 11. Versions a un seul graphique (deck v2 : une figure par slide)
mods = ["Règle\n4 semaines", "FLAML", "H2O (DRF)", "LightGBM\nratio"]
wm = [B["test"]["wmape"], FL["test"]["wmape"], H2["test"]["wmape"], M["test"]["wmape"]]
fig, ax = plt.subplots(figsize=(7.4, 4.6))
ax.bar(mods, np.array(wm) * 100, color=[GRIS, ROUGE, ORANGE, VERT])
ax.axhline(P["validation"]["seuil_wmape"] * 100, color=VERT_F, ls="--", lw=1.6)
ax.text(3.48, P["validation"]["seuil_wmape"] * 100 + 1.7, "objectif ≤ 7,3 %", ha="right", color=VERT_F, fontsize=14,
        fontweight="bold", bbox=dict(facecolor="white", edgecolor="none", pad=1))
for i, v_ in enumerate(wm):
    y_ = v_ * 100 - 0.7 if abs(v_ * 100 - 0.7 - 7.3) > 0.4 else 7.3 - 0.8      # jamais sur la ligne du seuil
    ax.text(i, y_, f"{fr(v_ * 100, 2)} %", ha="center", fontsize=15, fontweight="bold", color="white")
ax.set_ylabel("WMAPE sur le test (%)")
ax.set_ylim(0, 10.8)
ax.set_title("Erreur des 4 approches sur les 8 semaines de test")
sauver(fig, "comparaison_wmape.png")

etapes = [("Règle\nactuelle", B["test"]["cout_mad"]), ("Règle\n+ marge k", M["regle_ajustee_test"]["cout_mad"]),
          ("Modèle\n+ marge k", M["test"]["cout_mad"])]
vals = [e[1] / 1e6 for e in etapes]
fig, ax = plt.subplots(figsize=(7.4, 4.6))
ax.bar([e[0] for e in etapes], vals, color=[GRIS, BLEU, VERT], width=0.6)
for i, v_ in enumerate(vals):
    ax.text(i, v_ + 0.08, f"{fr(v_, 2)} M", ha="center", fontsize=15, fontweight="bold")
ax.text(0.5, vals[0] + 0.55, f"−{fr(CH['gain_marge'] / 1e6, 2)} M", ha="center", color=BLEU, fontsize=15, fontweight="bold")
ax.text(1.5, vals[1] + 0.55, f"−{fr(CH['gain_modele'] / 1e6, 2)} M", ha="center", color=VERT, fontsize=15, fontweight="bold")
ax.set_ylim(0, 7.2)
ax.set_ylabel("coût des erreurs (M MAD)")
ax.set_title("Coût sur les 8 semaines de test")
sauver(fig, "gain_cascade.png")

json.dump(CH, open(SORTIE / "chiffres_calcules.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(CH, ensure_ascii=False, indent=1))
