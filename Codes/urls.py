from django.urls import path
from . import views

app_name = 'Codes'

urlpatterns = [
    # Page d'authentification principale
    path('', views.authentifier_par_code, name='authentification'),
    path('deconnexion/', views.deconnexion, name='deconnexion'),
    
    # URLs administration - NOTE: sans le préfixe 'admin/'
    path('controle/', views.tableau_controle, name='tableau_controle'),
    path('couper-votes/', views.couper_votes, name='couper_votes'),
    path('bloquer-codes-utilises/', views.bloquer_codes_utilises, name='bloquer_codes_utilises'),
    path('generer-8000-codes/', views.generer_8000_codes, name='generer_8000_codes'),
    path('afficher-codes/', views.afficher_codes, name='afficher_codes'),
    path('exporter-codes-excel/', views.exporter_codes_excel, name='exporter_codes_excel'),
    path('exporter-codes-utilises-excel/', views.exporter_codes_utilises_excel, name='exporter_codes_utilises_excel'),
]