# Tests du site (le TP11 n'en avait pas : fraude/tests.py etait vide).
# L'API est simulee (unittest.mock) : les tests ne dependent ni du modele ni du serveur.
# Usage (depuis web/) : python manage.py test
from unittest import mock

import requests
from django.conf import settings
from django.core.cache import cache
from django.test import TestCase
from django.utils.timezone import localtime

from .models import CommandeConseillee

SEMAINE = "2017-08-14"
FORM = {"magasin": 44, "rayon": "DAIRY", "semaine": SEMAINE, "promo": "", "jours_ouverts": 7}


def ligne(rayon="DAIRY", prevision=18600.4, regle=17623.2, promo=180, marge=0.0):
    return {"magasin": 44, "rayon": rayon, "semaine": SEMAINE, "promo": promo, "prevision": prevision,
            "commande_conseillee": round(prevision * (1 + marge), 1), "regle_4_semaines": regle,
            "magasin_ferme": False}


def reponse(json_, code=200):
    r = mock.Mock(status_code=code)
    r.json.return_value = json_
    if code >= 400:
        r.raise_for_status.side_effect = requests.HTTPError(response=r)
    return r


def reponse_magasin(id_requete="ef56ab78"):
    lignes = [ligne("DAIRY"), ligne("GROCERY I", 67290.4, 70370.0, 50, marge=0.17)]
    return reponse({"magasin": 44, "semaine": SEMAINE, "lignes": lignes,
                    "total_commande_conseillee": sum(l["commande_conseillee"] for l in lignes),
                    "total_regle_4_semaines": 87993.2, "version_modele": "7", "id_requete": id_requete})


class BaseTests(TestCase):
    """Le voyant du bandeau interroge l'API (/health) : simule aussi, pour ne jamais sortir du test."""
    def setUp(self):
        cache.clear()
        p = mock.patch("commandes.context_processors.requests.get", side_effect=requests.ConnectionError())
        self.get = p.start()
        self.addCleanup(p.stop)


class CommanderTests(BaseTests):
    @mock.patch("commandes.views.requests.post")
    def test_formulaire_invalide_sans_appel_api(self, post):
        for champ, valeur in [("magasin", 99), ("magasin", 0), ("rayon", "TELEPHONES"), ("promo", -1),
                              ("jours_ouverts", 8), ("semaine", "2017-08-15")]:   # 15/08 : un mardi
            r = self.client.post("/", dict(FORM, **{champ: valeur}))
            self.assertEqual(r.status_code, 200)
            self.assertTrue(r.context["form"].errors, champ)
        post.assert_not_called()                       # refuse par Django, l'API n'est jamais appelee
        self.assertEqual(CommandeConseillee.objects.count(), 0)

    @mock.patch("commandes.views.requests.post")
    def test_magasin_99_refuse_avec_message(self, post):
        r = self.client.post("/", dict(FORM, magasin=99))
        self.assertContains(r, "Magasin inconnu : l&#x27;enseigne compte 54 magasins")
        self.assertIsNone(r.context["resultat"])
        post.assert_not_called()

    @mock.patch("commandes.views.requests.post")
    def test_un_rayon_historique_et_tracabilite(self, post):
        post.return_value = reponse(dict(ligne(), version_modele="7", id_requete="ab12cd34"))
        r = self.client.post("/", FORM)
        self.assertContains(r, "ab12cd34")             # la reference affichee = celle du journal de l'API
        self.assertContains(r, "ventes v7")
        self.assertContains(r, "17 623")          # la regle des 4 semaines a cote de la prevision
        url, = post.call_args.args
        kw = post.call_args.kwargs
        self.assertTrue(url.endswith("/v1/predict"))
        self.assertEqual(kw["timeout"], 5)
        self.assertEqual(kw["headers"]["X-API-Key"], settings.API_KEY)   # la cle part du serveur
        self.assertNotIn("promo", kw["json"])         # vide : l'API reprend la promo de la semaine derniere
        c = CommandeConseillee.objects.get()
        self.assertEqual((c.magasin, c.rayon, str(c.semaine), c.promo, c.version_modele, c.id_requete),
                         (44, "DAIRY", SEMAINE, 180, "7", "ab12cd34"))
        self.assertNotContains(r, settings.API_KEY)   # la cle n'est jamais envoyee au navigateur

    @mock.patch("commandes.views.requests.post")
    def test_tout_le_magasin(self, post):
        post.return_value = reponse_magasin()
        r = self.client.post("/", dict(FORM, rayon=""))
        self.assertTrue(post.call_args.args[0].endswith("/v1/predict_magasin"))
        self.assertEqual(CommandeConseillee.objects.filter(id_requete="ef56ab78").count(), 2)
        self.assertContains(r, "graphique-rayons")      # le graphique des plus gros rayons

    @mock.patch("commandes.views.requests.post")
    def test_page_de_resultat(self, post):
        post.return_value = reponse_magasin()
        r = self.client.post("/", dict(FORM, rayon=""))
        res = r.context["resultat"]
        # chiffres cles : total conseille, total de la regle, ecart en unites et en %
        self.assertAlmostEqual(res["total"], 18600.4 + 78729.8)
        self.assertAlmostEqual(res["total_regle"], 17623.2 + 70370.0)
        self.assertAlmostEqual(res["ecart"], res["total"] - res["total_regle"])
        self.assertAlmostEqual(res["ecart_pct"], res["ecart"] / res["total_regle"] * 100)
        # tableau : frais ou sec, marge lue dans la reponse (0 % frais, +17 % sec), plus gros rayon en premier
        grocery, dairy = res["lignes"]
        self.assertEqual((grocery["rayon"], grocery["frais"], round(grocery["marge"])), ("GROCERY I", False, 17))
        self.assertEqual((dairy["rayon"], dairy["frais"], round(dairy["marge"])), ("DAIRY", True, 0))
        self.assertContains(r, '<span class="etiquette frais">frais</span>', html=True)
        self.assertContains(r, "+17 %")
        self.assertContains(r, "97 330")           # total conseille affiche (18 600 + 78 730)
        self.assertEqual(res["graphique"]["rayons"], ["GROCERY I", "DAIRY"])
        self.assertContains(r, "chart.umd.min.js")       # Chart.js servi par le site, pas par un CDN
        self.assertNotContains(r, "cdn.")
        self.assertContains(r, "/export/ef56ab78.csv")

    @mock.patch("commandes.views.requests.post")
    def test_export_csv(self, post):
        post.return_value = reponse_magasin()
        self.client.post("/", dict(FORM, rayon=""))
        r = self.client.get("/export/ef56ab78.csv")
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/csv", r["Content-Type"])
        texte = r.content.decode("utf-8-sig")
        self.assertIn("magasin;semaine;rayon;frais", texte)
        self.assertIn("44;2017-08-14;DAIRY;oui;180;18600,4;18600,4;17623,2", texte)
        self.assertEqual(self.client.get("/export/inconnu.csv").status_code, 404)

    def test_promo_sans_rayon_refusee(self):
        r = self.client.post("/", dict(FORM, rayon="", promo=10))
        self.assertIn("promo", r.context["form"].errors)

    @mock.patch("commandes.views.requests.post")
    def test_mode_hors_ligne(self, post):
        post.return_value = reponse(dict(ligne(), version_modele="7", id_requete="11112222"))
        self.client.post("/", FORM)                    # une premiere commande, enregistree
        post.side_effect = requests.ConnectionError()  # puis l'API s'arrete
        r = self.client.post("/", FORM)
        date = localtime(CommandeConseillee.objects.get().date).strftime("%d/%m/%Y")
        self.assertContains(r, f"API indisponible : affichage de la dernière commande connue du {date}")
        self.assertContains(r, "11112222")             # la derniere commande conseillee, meme presentation
        self.assertContains(r, "Commande conseillée")
        self.assertContains(r, "hors ligne")           # le voyant du bandeau passe au rouge
        self.assertFalse(r.context["api_en_ligne"])

    @mock.patch("commandes.views.requests.post", side_effect=requests.Timeout())
    def test_delai_depasse_sans_historique(self, post):
        r = self.client.post("/", FORM)
        self.assertContains(r, "aucune commande conseillée enregistrée")

    @mock.patch("commandes.views.requests.post")
    def test_rayon_non_tenu_et_semaine_refusee(self, post):
        post.return_value = reponse({"detail": "rayon non tenu"}, 404)
        self.assertContains(self.client.post("/", FORM), "ne tient pas ce rayon")
        post.return_value = reponse({"detail": "..."}, 422)
        self.assertContains(self.client.post("/", dict(FORM, semaine="2017-08-21")), "Demande refusée")
        self.assertEqual(CommandeConseillee.objects.count(), 0)


class BandeauTests(BaseTests):
    def test_voyant_et_version(self):
        self.get.side_effect = None
        self.get.return_value = mock.Mock(status_code=200, **{"json.return_value": {"version_modele": "18"}})
        r = self.client.get("/")
        self.assertContains(r, "v18")
        self.assertContains(r, "en ligne")
        for appel in self.get.call_args_list:          # jamais plus de 2 s d'attente par page
            self.assertEqual(appel.kwargs["timeout"], 2)

    def test_api_arretee(self):
        r = self.client.get("/")
        self.assertContains(r, "API hors ligne")


class HistoriqueTests(BaseTests):
    def creer(self, id_requete, magasin, semaine, rayons=("EGGS",)):
        for rayon in rayons:
            CommandeConseillee.objects.create(magasin=magasin, semaine=semaine, rayon=rayon, promo=0,
                                              prevision=10, commande_conseillee=10, regle_4_semaines=12,
                                              version_modele="7", id_requete=id_requete)

    def test_historique(self):
        self.creer("99990000", 3, SEMAINE, ("EGGS", "DAIRY"))
        r = self.client.get("/historique/")
        self.assertContains(r, "99990000")
        d, = r.context["page"]                         # une ligne par demande, pas par rayon
        self.assertEqual((d["rayons"], d["total"]), (2, 20))

    def test_filtres(self):
        self.creer("aaaa0001", 3, "2017-08-07")
        self.creer("aaaa0002", 3, SEMAINE)
        self.creer("aaaa0003", 44, SEMAINE)
        ids = lambda r: {d["id_requete"] for d in r.context["page"]}
        self.assertEqual(ids(self.client.get("/historique/?magasin=3")), {"aaaa0001", "aaaa0002"})
        self.assertEqual(ids(self.client.get(f"/historique/?semaine={SEMAINE}")), {"aaaa0002", "aaaa0003"})
        self.assertEqual(ids(self.client.get(f"/historique/?magasin=3&semaine={SEMAINE}")), {"aaaa0002"})

    def test_tri_et_pagination(self):
        import datetime
        from django.utils import timezone
        for i in range(25):                            # dates distinctes (l'horloge Windows est grossiere)
            self.creer(f"p{i:07d}", 1, SEMAINE)
            CommandeConseillee.objects.filter(id_requete=f"p{i:07d}").update(
                date=timezone.now() - datetime.timedelta(minutes=100 - i))
        r = self.client.get("/historique/")
        page = r.context["page"]
        self.assertEqual((len(page), page.paginator.num_pages), (20, 2))
        self.assertEqual(page[0]["id_requete"], "p0000024")     # la plus recente en premier
        self.assertEqual(len(self.client.get("/historique/?page=2").context["page"]), 5)


CSV_EXEMPLE = """donnees_fin,semaine,version_champion,wmape,biais,wmape_regle,cout_mad,cout_mad_regle,psi_ventes_s1,psi_moy_4s,psi_promo,psi_promo_relative,psi_prevision,alertes,decision,candidat,cout_candidat,cout_champion
2017-07-23,2017-07-17,14,0.07,-0.0369,0.08,459732.0,649809.0,0.0012,0.0012,0.0597,0.1031,0.0019,,promu,15,3597184.0,3937168.0
2017-07-30,2017-07-24,15,0.088,-0.0655,0.0751,554505.0,784026.0,0.0038,0.0013,0.0412,0.1694,0.0024,WMAPE 8.8% pire que la regle des 4 semaines (7.5%),garde,16,3718661.0,3670896.0
2017-08-13,2017-08-07,17,0.0846,0.0389,0.1456,555777.0,853661.0,0.0059,0.0027,0.0208,0.0121,0.002,,promu,18,3891714.0,3896648.0
2017-08-13 (derive simulee),2017-08-07,18,0.135,0.115,0.1456,957675.0,853661.0,0.0059,0.0027,0.3793,2.0755,0.0056,[SIMULATION] PSI promo = 0.38 > 0.2 ; [SIMULATION] PSI promo_relative = 2.08 > 0.2 ; [SIMULATION] WMAPE 13.5% > 10%,non evaluee (derive simulee),,,
"""


class SurveillanceTests(BaseTests):
    """Le tableau de bord lit un journal d'exemple (jamais reports/surveillance.csv) et ne l'ecrit pas."""
    def setUp(self):
        super().setUp()
        import tempfile
        from pathlib import Path
        self.dossier = tempfile.TemporaryDirectory()
        self.addCleanup(self.dossier.cleanup)
        self.csv = Path(self.dossier.name) / "surveillance.csv"
        self.csv.write_text(CSV_EXEMPLE, encoding="utf-8")
        p = self.settings(SURVEILLANCE_CSV=self.csv)
        p.enable()
        self.addCleanup(p.disable)

    def test_page_generee_avec_derive_simulee(self):
        avant = self.csv.read_bytes()
        r = self.client.get("/surveillance/")
        self.assertEqual(r.status_code, 200)
        tdb = r.context["tdb"]
        # dernier cycle reel (13/08), pas la ligne simulee : chiffres exacts du CSV, au format francais
        self.assertEqual(tdb["dernier"]["donnees_fin"].isoformat(), "2017-08-13")
        self.assertEqual(tdb["en_service"], "18")
        c = tdb["cartes"]
        self.assertEqual((c["wmape"], c["wmape_regle"], c["ecart_pts"]), ("8,5 %", "14,6 %", "−6,1 pt"))
        self.assertEqual((c["cout"], c["cout_regle"], c["economie"]),
                         ("555 777", "853 661", "297 884"))
        self.assertEqual((c["psi"], c["psi_voyant"], c["nb_alertes"], c["nb_cycles"]), ("0,02", "vert", 1, 3))
        # graphiques : 3 cycles reels, la derive simulee (PSI 2,08) en est exclue
        g = tdb["graphiques"]
        self.assertEqual(g["dates"], ["23/07", "30/07", "13/08"])
        self.assertEqual(g["alerte"], [False, True, False])
        self.assertLess(max(g["psi"]), 0.2)
        self.assertEqual((g["seuil_psi"], g["seuil_wmape"]), (0.2, 10.0))   # lus dans params.yaml
        self.assertEqual(tdb["titre_erreur"], "Erreur par semaine : le modèle fait mieux que la règle, sauf le 30/07")
        # tableau : du plus recent au plus ancien, etiquettes de decision, message d'alerte lisible
        self.assertEqual([x["donnees_fin"].isoformat() for x in tdb["tableau"]],
                         ["2017-08-13", "2017-07-30", "2017-07-23"])
        self.assertContains(r, "v16 refusée, v15 gardée")
        self.assertContains(r, "WMAPE 8,8 % pire que la règle des 4 semaines (7,5 %)")
        self.assertContains(r, '<tr class="en-alerte">')
        # encart de la derive simulee
        s, = tdb["simulees"]
        self.assertEqual((s["psi_max_fr"], s["wmape_fr"], len(s["alertes"])), ("2,08", "13,5 %", 3))
        self.assertContains(r, "Test de dérive simulée")
        self.assertContains(r, "chart.umd.min.js")
        self.assertNotContains(r, "cdn.")
        self.assertEqual(self.csv.read_bytes(), avant)            # lecture seule

    def test_filtre_alertes(self):
        tdb = self.client.get("/surveillance/?alertes=1").context["tdb"]
        self.assertEqual([x["donnees_fin"].isoformat() for x in tdb["tableau"]], ["2017-07-30"])

    def test_journal_absent(self):
        self.csv.unlink()
        r = self.client.get("/surveillance/")
        self.assertContains(r, "Journal de surveillance introuvable")

    def test_lien_dans_le_bandeau(self):
        self.assertContains(self.client.get("/"), 'href="/surveillance/"')