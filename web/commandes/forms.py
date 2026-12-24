# adapte de tp-mlops/tp11-projet/web_django/fraude/forms.py (TP11)
# Les memes bornes que l'API : une saisie invalide est refusee ici, sans appeler l'API.
from django import forms
from django.conf import settings

from .magasins import MAGASINS

RAYONS = ["AUTOMOTIVE", "BABY CARE", "BEAUTY", "BEVERAGES", "BOOKS", "BREAD/BAKERY", "CELEBRATION",
          "CLEANING", "DAIRY", "DELI", "EGGS", "FROZEN FOODS", "GROCERY I", "GROCERY II", "HARDWARE",
          "HOME AND KITCHEN I", "HOME AND KITCHEN II", "HOME APPLIANCES", "HOME CARE", "LADIESWEAR",
          "LAWN AND GARDEN", "LINGERIE", "LIQUOR,WINE,BEER", "MAGAZINES", "MEATS", "PERSONAL CARE",
          "PET SUPPLIES", "PLAYERS AND ELECTRONICS", "POULTRY", "PREPARED FOODS", "PRODUCE",
          "SCHOOL AND OFFICE SUPPLIES", "SEAFOOD"]       # les 33 rayons de Favorita (reports/categories.json)

# Rayons frais (perissables) : la meme liste que params.yaml -> cout.rayons_perissables
PERISSABLES = {"PRODUCE", "DAIRY", "MEATS", "POULTRY", "SEAFOOD", "BREAD/BAKERY", "DELI", "EGGS",
               "PREPARED FOODS"}

# Suggestions du champ Magasin (« 44 · Quito · type A ») ; on peut toujours taper un autre numero,
# qui est alors refuse par les bornes 1 a 54 (demonstration du magasin 99).
SUGGESTIONS_MAGASINS = [(n, f"{n} · {ville} · type {t}") for n, (ville, t) in MAGASINS.items()]


class CommandeForm(forms.Form):
    magasin = forms.IntegerField(
        label="Magasin", min_value=1, max_value=54,
        widget=forms.NumberInput(attrs={"list": "liste-magasins", "placeholder": "ex. 44"}),
        help_text="Tapez le numéro (1 à 54) ou choisissez-le dans la liste.",
        error_messages={"max_value": "Magasin inconnu : l'enseigne compte 54 magasins (1 à 54).",
                        "min_value": "Magasin inconnu : l'enseigne compte 54 magasins (1 à 54)."})
    rayon = forms.ChoiceField(label="Rayon", required=False,
                              choices=[("", "Tous les rayons du magasin")] + [(r, r) for r in RAYONS],
                              help_text="Laissez « Tous les rayons » pour la commande complète du magasin.")
    semaine = forms.DateField(label="Semaine (lundi)", initial=lambda: settings.SEMAINE_A_PREVOIR,
                              widget=forms.DateInput(attrs={"type": "date"}),
                              help_text="Le lundi de la semaine à commander.")
    promo = forms.IntegerField(label="Articles en promotion", required=False, min_value=0, max_value=100_000,
                               help_text="Vide : la même promotion que la semaine dernière.")
    jours_ouverts = forms.IntegerField(label="Jours d'ouverture prévus", min_value=0, max_value=7, initial=7,
                                       help_text="De 0 (magasin fermé) à 7.")

    def clean_semaine(self):
        s = self.cleaned_data["semaine"]
        if s.weekday() != 0:                           # maille : semaine du lundi au dimanche
            raise forms.ValidationError("Choisissez un lundi.")
        return s

    def clean(self):
        d = super().clean()
        if d.get("promo") is not None and not d.get("rayon"):
            self.add_error("promo", "La promotion se saisit pour un rayon ; pour tout le magasin, "
                                    "laissez vide (promotion de la semaine dernière).")
        return d


class FiltreHistorique(forms.Form):
    """Filtres de la page Historique (facultatifs)."""
    magasin = forms.IntegerField(label="Magasin", required=False, min_value=1, max_value=54,
                                 widget=forms.NumberInput(attrs={"list": "liste-magasins", "placeholder": "Tous"}))
    semaine = forms.DateField(label="Semaine (lundi)", required=False,
                              widget=forms.DateInput(attrs={"type": "date"}))
