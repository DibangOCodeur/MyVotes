from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone
from .decorators import electeur_required, a_pas_vote_required
from .models import Election, Candidat, Vote, Electeur
from Codes.models import CodeAcces

def get_client_ip(request):
    """Récupère l'adresse IP du client"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

# ===== PAGES PUBLIQUES =====

def accueil(request):
    """Page d'accueil du site"""
    elections_actives = Election.objects.filter(status='active')[:3]
    elections_terminees = Election.objects.filter(status='terminee')[:3]
    
    context = {
        'elections_actives': elections_actives,
        'elections_terminees': elections_terminees,
    }
    
    return render(request, 'Votes/accueil.html', context)

from Codes.models import CodeAcces

def resultats_election(request, election_id):
    """Affiche les résultats d'une élection (accessible à tous)"""
    election = get_object_or_404(Election, id=election_id)
    
    # Vérifier si l'utilisateur est authentifié
    if not request.user.is_authenticated:
        messages.info(request, "Connectez-vous pour voir les résultats détaillés.")
        return redirect('Codes:authentification')
    
    # Les résultats sont accessibles à tous les utilisateurs authentifiés
    # (électeurs ET administrateurs)
    resultats = election.get_resultats()
    total_votes = election.get_total_votes()
    taux_participation = election.get_taux_participation()
    
    context = {
        'election': election,
        'resultats': resultats,
        'total_votes': total_votes,
        'taux_participation': taux_participation,
        'candidat_gagnant': election.get_candidat_gagnant(),
        'votes_coupes': CodeAcces.votes_sont_coupes(),  # Nouveau contexte
    }
    
    return render(request, 'Votes/resultats_election.html', context)

def scores_candidats(request, election_id):
    """Affiche les scores des candidats (accessible à tous)"""
    election = get_object_or_404(Election, id=election_id)
    
    # Vérifier si l'utilisateur est authentifié
    if not request.user.is_authenticated:
        messages.info(request, "Connectez-vous pour voir les scores détaillés.")
        return redirect('Codes:authentification')
    
    # Accessible à tous les utilisateurs authentifiés
    candidats = election.candidats.all()
    
    scores = []
    for candidat in candidats:
        scores.append({
            'candidat': candidat,
            'votes': candidat.get_nb_votes(),
            'pourcentage': candidat.get_pourcentage(),
            'suffrages': candidat.get_suffrages(),
            'position': candidat.get_position(),
        })
    
    # Trier par nombre de votes décroissant
    scores.sort(key=lambda x: x['votes'], reverse=True)
    
    context = {
        'election': election,
        'scores': scores,
        'total_votes': election.get_total_votes(),
        'votes_coupes': CodeAcces.votes_sont_coupes(),  # Nouveau contexte
    }
    
    return render(request, 'Votes/scores_candidats.html', context)

def scores_candidats(request, election_id):
    """Affiche les scores des candidats (publique)"""
    election = get_object_or_404(Election, id=election_id)
    
    if election.status not in ['active', 'terminee'] and not request.user.is_staff:
        messages.warning(request, "Les scores ne sont pas encore disponibles.")
        return redirect('Votes:accueil')
    
    candidats = election.candidats.all()
    
    scores = []
    for candidat in candidats:
        scores.append({
            'candidat': candidat,
            'votes': candidat.get_nb_votes(),
            'pourcentage': candidat.get_pourcentage(),
            'suffrages': candidat.get_suffrages(),
            'position': candidat.get_position(),
        })
    
    # Trier par nombre de votes décroissant
    scores.sort(key=lambda x: x['votes'], reverse=True)
    
    context = {
        'election': election,
        'scores': scores,
        'total_votes': election.get_total_votes(),
    }
    
    return render(request, 'Votes/scores_candidats.html', context)

# ===== PAGES ÉLECTEURS =====

@login_required
@electeur_required
def liste_elections(request):
    """Affiche la liste des élections disponibles pour l'électeur"""
    elections = Election.objects.filter(status='active')
    votes_coupes = CodeAcces.votes_sont_coupes()
    
    # Si c'est un administrateur, afficher toutes les élections sans restrictions
    if request.user.is_staff:
        elections_avec_statut = []
        for election in elections:
            elections_avec_statut.append({
                'election': election,
                'a_deja_vote': False,
                'peut_voter': False,
                'est_en_cours': election.est_en_cours(),
            })
        
        context = {
            'elections_avec_statut': elections_avec_statut,
            'est_administrateur': True,
            'votes_coupes': votes_coupes,
        }
        return render(request, 'Votes/liste_elections.html', context)
    
    # Pour les électeurs normaux
    electeur = request.user.electeur
    
    elections_avec_statut = []
    for election in elections:
        a_deja_vote = electeur.a_deja_vote(election)
        # Si les votes sont coupés, personne ne peut voter
        peut_voter = electeur.peut_voter(election) and not votes_coupes and not a_deja_vote
        
        elections_avec_statut.append({
            'election': election,
            'a_deja_vote': a_deja_vote,
            'peut_voter': peut_voter,
            'est_en_cours': election.est_en_cours(),
        })
    
    context = {
        'elections_avec_statut': elections_avec_statut,
        'electeur': electeur,
        'est_administrateur': False,
        'votes_coupes': votes_coupes,
    }
    
    return render(request, 'Votes/liste_elections.html', context)

@login_required
@electeur_required
@a_pas_vote_required
def detail_election(request, election_id):
    """Affiche les détails d'une élection et les candidats"""
    election = get_object_or_404(Election, id=election_id, status='active')
    electeur = request.user.electeur
    
    # Vérifier si l'élection est en cours
    if not election.est_en_cours():
        messages.error(request, "Cette élection n'est pas active pour le moment.")
        return redirect('Votes:liste_elections')
    
    candidats = election.candidats.all().order_by('ordre_affichage')
    
    context = {
        'election': election,
        'candidats': candidats,
        'electeur': electeur,
    }
    
    return render(request, 'Votes/detail_election.html', context)


@login_required
@electeur_required
@a_pas_vote_required
def voter(request, election_id, candidat_id):
    """Enregistre le vote d'un électeur"""
    if request.method == 'POST':
        election = get_object_or_404(Election, id=election_id, status='active')
        candidat = get_object_or_404(Candidat, id=candidat_id, election=election)
        electeur = request.user.electeur
        
        # Vérifications de sécurité
        if not election.est_en_cours():
            messages.error(request, "Cette élection n'est pas active pour le moment.")
            return redirect('Votes:liste_elections')
        
        if not electeur.peut_voter(election):
            messages.error(request, "Vous ne pouvez pas voter pour cette élection.")
            return redirect('Votes:liste_elections')
        
        # Vérifier si l'électeur n'a pas déjà voté pour cette élection
        if Vote.objects.filter(election=election, electeur=electeur).exists():
            messages.error(request, "Vous avez déjà voté pour cette élection.")
            return redirect('Votes:liste_elections')
        
        try:
            # Créer le vote
            vote = Vote.objects.create(
                election=election,
                candidat=candidat,
                electeur=electeur,
                ip_vote=get_client_ip(request)
            )
            
            # Marquer l'électeur comme ayant voté
            electeur.marquer_comme_a_vote()
            
            # Marquer le code comme utilisé
            electeur.code_acces.utiliser(request.user, get_client_ip(request))
            
            messages.success(request, f"Vote enregistré avec succès pour {candidat.prenom} {candidat.nom} !")
            
            # Rediriger vers la confirmation avec l'ID du vote créé
            return redirect('Votes:confirmation_vote', vote_id=vote.id)
            
        except Exception as e:
            messages.error(request, f"Erreur lors de l'enregistrement du vote : {str(e)}")
            return redirect('Votes:detail_election', election_id=election_id)
    
    # Si la méthode n'est pas POST, rediriger
    return redirect('Votes:liste_elections')


@login_required
@electeur_required
def confirmation_vote(request, vote_id):
    """Affiche la confirmation du vote"""
    try:
        vote = get_object_or_404(Vote, id=vote_id, electeur=request.user.electeur)
        
        context = {
            'vote': vote,
            'election': vote.election,
            'candidat': vote.candidat,
        }
        
        return render(request, 'Votes/confirmation_vote.html', context)
        
    except Vote.DoesNotExist:
        messages.error(request, "Vote non trouvé.")
        return redirect('Votes:liste_elections')

@login_required
@electeur_required
def historique_votes(request):
    """Affiche l'historique des votes de l'électeur ou le tableau général pour les admins"""
    
    # Si c'est un administrateur, afficher tous les votes
    if request.user.is_staff:
        votes = Vote.objects.all().select_related('election', 'candidat', 'electeur__user').order_by('-date_vote')
        
        # Calculer les statistiques dans la vue
        total_votes = votes.count()
        electeurs_uniques = votes.values('electeur').distinct().count()
        elections_uniques = votes.values('election').distinct().count()
        candidats_uniques = votes.values('candidat').distinct().count()
        
        context = {
            'votes': votes,
            'est_administrateur': True,
            'total_votes': total_votes,
            'electeurs_uniques': electeurs_uniques,
            'elections_uniques': elections_uniques,
            'candidats_uniques': candidats_uniques,
        }
        return render(request, 'Votes/historique_votes.html', context)
    
    # Pour les électeurs normaux
    electeur = request.user.electeur
    votes = Vote.objects.filter(electeur=electeur).select_related('election', 'candidat')
    
    context = {
        'votes': votes,
        'electeur': electeur,
        'est_administrateur': False,
    }
    
    return render(request, 'Votes/historique_votes.html', context)
    
    # Pour les électeurs normaux
    electeur = request.user.electeur
    votes = Vote.objects.filter(electeur=electeur).select_related('election', 'candidat')
    
    context = {
        'votes': votes,
        'electeur': electeur,
        'est_administrateur': False,
    }
    
    return render(request, 'Votes/historique_votes.html', context)

# ===== PAGES ADMINISTRATION =====

@login_required
@user_passes_test(lambda u: u.is_staff)
def tableau_bord_admin(request):
    """Tableau de bord administratif complet"""
    elections = Election.objects.all()
    total_electeurs = Electeur.objects.count()
    total_votes = Vote.objects.count()
    
    # Statistiques des codes
    codes_actifs = CodeAcces.objects.filter(status='actif').count()
    codes_utilises = CodeAcces.objects.filter(status='utilise').count()
    codes_bloques = CodeAcces.objects.filter(status='bloque').count()
    total_codes = CodeAcces.objects.count()
    
    stats_elections = []
    for election in elections:
        total_votes_election = election.get_total_votes()
        participation = election.get_taux_participation()
        
        stats_elections.append({
            'election': election,
            'total_votes': total_votes_election,
            'participation': participation,
            'nombre_candidats': election.get_nombre_candidats(),
        })
    
    context = {
        'stats_elections': stats_elections,
        'total_electeurs': total_electeurs,
        'total_votes': total_votes,
        'codes_actifs': codes_actifs,
        'codes_utilises': codes_utilises,
        'codes_bloques': codes_bloques,
        'total_codes': total_codes,
    }
    
    return render(request, 'Votes/tableau_bord_admin.html', context)