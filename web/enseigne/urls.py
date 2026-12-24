# adapte de tp-mlops/tp11-projet/web_django/banque/urls.py (TP11)
from django.contrib import admin
from django.urls import path

from commandes import views

urlpatterns = [
    path("", views.commander, name="commander"),               # la page du chef de rayon
    path("historique/", views.historique, name="historique"),  # les commandes conseillees
    path("surveillance/", views.surveillance, name="surveillance"),   # tableau de bord (lecture seule)
    path("export/<str:id_requete>.csv", views.exporter_csv, name="exporter_csv"),   # une commande en CSV
    path("admin/", admin.site.urls),                           # l'administration
]
