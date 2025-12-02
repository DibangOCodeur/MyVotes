from django.urls import path
from . import views

app_name = 'Votes'

urlpatterns = [
    path('', views.accueil, name='accueil'),
    path('elections/', views.liste_elections, name='liste_elections'),
    path('election/<int:election_id>/', views.detail_election, name='detail_election'),
    path('election/<int:election_id>/voter/<int:candidat_id>/', views.voter, name='voter'),
    path('confirmation/<int:vote_id>/', views.confirmation_vote, name='confirmation_vote'),
    path('mon-historique/', views.historique_votes, name='historique_votes'),
    path('resultats/<int:election_id>/', views.resultats_election, name='resultats_election'),
    path('scores/<int:election_id>/', views.scores_candidats, name='scores_candidats'),
    path('admin/tableau-bord/', views.tableau_bord_admin, name='tableau_bord_admin'),
    path('admin/second-tour/<int:election_id>/', views.admin_second_tour, name='admin_second_tour'),
]