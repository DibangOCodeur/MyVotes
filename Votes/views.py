# Votes/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum, Count, F, Q
from django.core.paginator import Paginator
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
    maintenant = timezone.now()
    
    # Élections actives (en cours)
    elections_actives = Election.objects.filter(
        status='active',
        date_debut__lte=maintenant,
        date_fin__gte=maintenant
    )[:3]
    
    # Élections terminées
    elections_terminees = Election.objects.filter(status='terminee').order_by('-date_fin')[:3]
    
    # Élections en second tour
    elections_second_tour = Election.objects.filter(status='second_tour')[:3]
    
    # Élections à venir
    elections_a_venir = Election.objects.filter(
        status='active',
        date_debut__gt=maintenant
    )[:3]
    
    # Statistiques générales
    total_elections = Election.objects.count()
    total_electeurs = Electeur.objects.count()
    total_votes = Vote.objects.count()
    
    context = {
        'elections_actives': elections_actives,
        'elections_terminees': elections_terminees,
        'elections_second_tour': elections_second_tour,
        'elections_a_venir': elections_a_venir,
        'total_elections': total_elections,
        'total_electeurs': total_electeurs,
        'total_votes': total_votes,
    }
    
    return render(request, 'Votes/accueil.html', context)

def resultats_election(request, election_id):
    """Affiche les résultats d'une élection basés sur les SCORES"""
    election = get_object_or_404(Election, id=election_id)
    
    # Vérifier les permissions d'accès
    if election.status == 'preparation' and not request.user.is_staff:
        messages.warning(request, "Cette élection est encore en préparation.")
        return redirect('Votes:accueil')
    
    # Récupérer les résultats BASÉS SUR LES SCORES
    resultats = []
    total_scores = election.get_total_scores()
    total_votes = election.get_total_votes()
    
    # Récupérer tous les candidats avec leurs scores
    candidats = election.candidats.all().annotate(
        score_actuel=F('score')
    ).order_by('-score')
    
    for candidat in candidats:
        # Calcul du pourcentage BASÉ SUR LE SCORE (avec 3 décimales)
        pourcentage = (candidat.score / total_scores * 100) if total_scores > 0 else 0
        
        # Calcul décimal pour chaque candidat (avec 3 décimales)
        calcul_candidat = (candidat.score * 100) / 6654
        
        resultats.append({
            'candidat': candidat,
            'score': candidat.score,
            'pourcentage': round(pourcentage, 3),  # 3 décimales au lieu de 2
            'calcul_candidat': round(calcul_candidat, 3),  # 3 décimales au lieu de 2
            'nb_votes': candidat.votes.count(),
            'position': None,
        })
    
    # Trier par score décroissant et calculer les positions
    resultats.sort(key=lambda x: x['score'], reverse=True)
    
    # Attribuer les positions (gestion des égalités)
    position = 1
    for i, resultat in enumerate(resultats):
        if i > 0 and resultat['score'] < resultats[i-1]['score']:
            position = i + 1
        resultat['position'] = position
    
    # Calculer le taux de participation (avec 3 décimales)
    electeurs_ayant_vote = Vote.objects.filter(election=election).values('electeur').distinct().count()
    total_electeurs = Electeur.objects.count()
    taux_participation = (electeurs_ayant_vote / total_electeurs * 100) if total_electeurs > 0 else 0
    
    # Calcul décimal pour la participation (avec 3 décimales)
    calcul_participation = (electeurs_ayant_vote * 100) / 6654
    
    # Détecter les candidats en tête
    candidats_en_tete = []
    if resultats:
        meilleur_score = resultats[0]['score']
        candidats_en_tete = [r['candidat'] for r in resultats if r['score'] == meilleur_score]
    
    # Vérifier si un second tour est nécessaire
    second_tour_necessaire = False
    if election.status == 'terminee' and not election.en_second_tour:
        if resultats:
            premier_pourcentage = resultats[0]['pourcentage']
            if premier_pourcentage <= 50 or len(candidats_en_tete) > 1:
                second_tour_necessaire = True
    
    # Détecter le gagnant
    candidat_gagnant = None
    if election.status == 'terminee' and not election.en_second_tour:
        if resultats and resultats[0]['pourcentage'] > 50:
            candidat_gagnant = resultats[0]['candidat']
    
    # Calcul décimal pour le total des scores (avec 3 décimales)
    resultat_calcule_total = (total_scores * 100) / 6654
    
    # Calcul décimal pour le total des votes (avec 3 décimales)
    calcul_total_votes = (total_votes * 100) / 6654
    
    context = {
        'election': election,
        'resultats': resultats,
        'total_scores': total_scores,
        'total_votes': total_votes,
        'taux_participation': round(taux_participation, 3),  # 3 décimales
        'candidats_en_tete': candidats_en_tete,
        'candidat_gagnant': candidat_gagnant,
        'second_tour_necessaire': second_tour_necessaire,
        'en_second_tour': election.en_second_tour,
        'votes_coupes': CodeAcces.votes_sont_coupes(),
        'electeurs_ayant_vote': electeurs_ayant_vote,
        'total_electeurs': total_electeurs,
        
        # CONTEXTES AVEC 3 DÉCIMALES
        'resultat_calcule_total': round(resultat_calcule_total, 3),  # 3 décimales
        'calcul_total_votes': round(calcul_total_votes, 3),  # 3 décimales
        'calcul_participation': round(calcul_participation, 3),  # 3 décimales
        
        # VERSIONS AVEC DIFFÉRENTES PRÉCISIONS (optionnel)
        'taux_participation_2dec': round(taux_participation, 2),  # 2 décimales
        'taux_participation_1dec': round(taux_participation, 1),  # 1 décimale
        'taux_participation_int': int(taux_participation),  # Entier
    }
    
    return render(request, 'Votes/resultats_election.html', context)

# Dans Votes/views.py - fonction scores_candidats
def scores_candidats(request, election_id):
    """Affiche les scores des candidats BASÉS SUR LES SCORES"""
    election = get_object_or_404(Election, id=election_id)
    
    # Vérifier les permissions
    if election.status not in ['active', 'terminee', 'second_tour'] and not request.user.is_staff:
        messages.warning(request, "Les scores ne sont pas encore disponibles.")
        return redirect('Votes:accueil')
    
    # Déterminer quels candidats afficher
    if election.en_second_tour:
        candidats = election.candidats_second_tour.all()
    else:
        candidats = election.candidats.all()
    
    # Récupérer les scores et calculer les pourcentages
    scores = []
    total_scores = election.get_total_scores()
    total_votes_calculated = 0  # Nouvelle variable
    
    # Annoter avec le score actuel
    candidats_annotated = candidats.annotate(score_actuel=F('score')).order_by('-score_actuel')
    
    position = 1
    dernier_score = None
    for index, candidat in enumerate(candidats_annotated):
        # Gestion des positions en cas d'égalité
        if dernier_score is not None and candidat.score_actuel < dernier_score:
            position = index + 1
        
        # Calcul du pourcentage BASÉ SUR LE SCORE
        pourcentage = (candidat.score_actuel / total_scores * 100) if total_scores > 0 else 0
        
        votes_candidat = candidat.votes.count()
        total_votes_calculated += votes_candidat  # Ajouter au total
        
        scores.append({
            'candidat': candidat,
            'score': candidat.score_actuel,
            'pourcentage': round(pourcentage, 2),
            'votes': votes_candidat,
            'position': position,
            'qualifie_second_tour': candidat.est_qualifie_second_tour(),
            'difference_score_votes': candidat.score_actuel - votes_candidat,
        })
        
        dernier_score = candidat.score_actuel
    
    # Calculer les statistiques
    max_score = max([s['score'] for s in scores]) if scores else 0
    avg_score = sum(s['score'] for s in scores) / len(scores) if scores else 0
    
    context = {
        'election': election,
        'scores': scores,
        'total_scores': total_scores,
        'total_votes_calculated': total_votes_calculated,  # Ajouté
        'max_score': max_score,
        'avg_score': round(avg_score, 2),
        'en_second_tour': election.en_second_tour,
        'votes_coupes': CodeAcces.votes_sont_coupes(),
    }
    
    return render(request, 'Votes/scores_candidats.html', context)

def details_second_tour(request, election_id):
    """Affiche les détails du second tour BASÉS SUR LES SCORES"""
    election = get_object_or_404(Election, id=election_id)
    
    if not election.en_second_tour and election.status != 'second_tour':
        messages.warning(request, "Cette élection n'est pas en second tour.")
        return redirect('Votes:resultats_election', election_id=election_id)
    
    # Récupérer les candidats du second tour avec leurs scores
    candidats_second_tour = election.candidats_second_tour.all().annotate(
        score_actuel=F('score')
    ).order_by('-score_actuel')
    
    # Récupérer les résultats du premier tour (basés sur les scores)
    candidats_premier_tour = election.candidats.all().annotate(
        score_actuel=F('score')
    ).order_by('-score_actuel')
    
    resultats_premier_tour = []
    total_scores_premier = sum(c.score_actuel for c in candidats_premier_tour)
    
    for candidat in candidats_premier_tour:
        pourcentage = (candidat.score_actuel / total_scores_premier * 100) if total_scores_premier > 0 else 0
        
        resultats_premier_tour.append({
            'candidat': candidat,
            'score': candidat.score_actuel,
            'pourcentage': round(pourcentage, 2),
            'est_qualifie': candidat.est_qualifie_second_tour(),
        })
    
    context = {
        'election': election,
        'candidats_second_tour': candidats_second_tour,
        'resultats_premier_tour': resultats_premier_tour,
        'total_scores_premier': total_scores_premier,
    }
    
    return render(request, 'Votes/details_second_tour.html', context)

# ===== PAGES ÉLECTEURS =====

@login_required
@electeur_required
def liste_elections(request):
    """Affiche la liste des élections disponibles pour l'électeur"""
    maintenant = timezone.now()
    elections = Election.objects.filter(status='active')
    votes_coupes = CodeAcces.votes_sont_coupes()
    
    # Si c'est un administrateur, afficher toutes les élections sans restrictions
    if request.user.is_staff:
        elections_avec_statut = []
        for election in elections:
            # Calculer les scores totaux pour cette élection
            total_scores = election.get_total_scores()
            
            elections_avec_statut.append({
                'election': election,
                'a_deja_vote': False,
                'peut_voter': False,
                'est_en_cours': election.est_en_cours(),
                'en_second_tour': election.en_second_tour,
                'total_scores': total_scores,
                'date_est_passee': election.date_fin < maintenant,
            })
        
        context = {
            'elections_avec_statut': elections_avec_statut,
            'est_administrateur': True,
            'votes_coupes': votes_coupes,
            'maintenant': maintenant,
        }
        return render(request, 'Votes/liste_elections.html', context)
    
    # Pour les électeurs normaux
    electeur = request.user.electeur
    
    elections_avec_statut = []
    for election in elections:
        a_deja_vote = electeur.a_deja_vote(election)
        
        # Vérifier si l'élection est en cours temporellement
        est_en_cours_temporel = election.date_debut <= maintenant <= election.date_fin
        
        # Si l'élection est en second tour, vérifier si l'électeur peut voter
        peut_voter = (
            est_en_cours_temporel and
            electeur.peut_voter(election) and 
            not votes_coupes and 
            not a_deja_vote
        )
        
        # Calculer les scores totaux pour cette élection
        total_scores = election.get_total_scores()
        
        elections_avec_statut.append({
            'election': election,
            'a_deja_vote': a_deja_vote,
            'peut_voter': peut_voter,
            'est_en_cours': est_en_cours_temporel,
            'en_second_tour': election.en_second_tour,
            'total_scores': total_scores,
            'date_est_passee': election.date_fin < maintenant,
        })
    
    context = {
        'elections_avec_statut': elections_avec_statut,
        'electeur': electeur,
        'est_administrateur': False,
        'votes_coupes': votes_coupes,
        'maintenant': maintenant,
    }
    
    return render(request, 'Votes/liste_elections.html', context)

@login_required
@electeur_required
@a_pas_vote_required
def detail_election(request, election_id):
    """Affiche les détails d'une élection et les candidats avec leurs SCORES"""
    election = get_object_or_404(Election, id=election_id, status='active')
    electeur = request.user.electeur
    maintenant = timezone.now()
    
    # Vérifier si l'élection est en cours temporellement
    if not election.est_en_cours():
        if election.date_fin < maintenant:
            messages.error(request, "Cette élection est terminée.")
        else:
            messages.error(request, "Cette élection n'a pas encore commencé.")
        return redirect('Votes:liste_elections')
    
    # Si l'élection est en second tour, n'afficher que les candidats qualifiés
    if election.en_second_tour:
        candidats = election.candidats_second_tour.all().order_by('ordre_affichage')
    else:
        candidats = election.candidats.all().order_by('ordre_affichage')
    
    # Annoter les candidats avec leurs scores actuels
    candidats_avec_scores = []
    for candidat in candidats:
        candidats_avec_scores.append({
            'candidat': candidat,
            'score': candidat.score,
            'pourcentage': candidat.get_pourcentage(),  # Cette méthode utilise déjà le score
            'nb_votes': candidat.votes.count(),
        })
    
    # Trier par score décroissant pour l'affichage
    candidats_avec_scores.sort(key=lambda x: x['score'], reverse=True)
    
    context = {
        'election': election,
        'candidats_avec_scores': candidats_avec_scores,
        'electeur': electeur,
        'en_second_tour': election.en_second_tour,
        'total_scores': election.get_total_scores(),
        'temps_restant': election.date_fin - maintenant if election.est_en_cours() else None,
    }
    
    return render(request, 'Votes/detail_election.html', context)

@login_required
@electeur_required
@a_pas_vote_required
def voter(request, election_id, candidat_id):
    """Enregistre le vote d'un électeur et met à jour le SCORE"""
    if request.method == 'POST':
        election = get_object_or_404(Election, id=election_id, status='active')
        
        # Vérifier si l'élection est en second tour
        if election.en_second_tour:
            candidat = get_object_or_404(Candidat, id=candidat_id, election=election)
            # Vérifier que le candidat est bien qualifié pour le second tour
            if not candidat.est_qualifie_second_tour():
                messages.error(request, "Ce candidat n'est pas qualifié pour le second tour.")
                return redirect('Votes:detail_election', election_id=election_id)
        else:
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
            # Stocker l'ancien score pour vérification
            ancien_score = candidat.score
            
            # Créer le vote (la méthode save() du modèle Vote incrémentera automatiquement le SCORE)
            vote = Vote.objects.create(
                election=election,
                candidat=candidat,
                electeur=electeur,
                ip_vote=get_client_ip(request)
            )
            
            # Recharger le candidat pour voir le nouveau score
            candidat.refresh_from_db()
            nouveau_score = candidat.score
            
            # Vérifier que le score a bien été incrémenté
            if nouveau_score == ancien_score + 1:
                messages.success(
                    request, 
                    f"Vote enregistré avec succès pour {candidat.prenom} {candidat.nom} ! " +
                    f"(Nouveau score: {candidat.score})"
                )
            else:
                messages.warning(
                    request, 
                    f"Vote enregistré mais score non mis à jour correctement. " +
                    f"Ancien: {ancien_score}, Nouveau: {nouveau_score}"
                )
            
            # Marquer l'électeur comme ayant voté
            electeur.marquer_comme_a_vote()
            
            # Marquer le code comme utilisé
            electeur.code_acces.utiliser(request.user, get_client_ip(request))
            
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
    """Affiche la confirmation du vote avec les SCORES mis à jour"""
    try:
        vote = get_object_or_404(Vote, id=vote_id, electeur=request.user.electeur)
        
        # Récupérer les scores mis à jour
        candidat = vote.candidat
        election = vote.election
        
        # Calculer le pourcentage BASÉ SUR LE SCORE
        total_scores = election.get_total_scores()
        pourcentage = (candidat.score / total_scores * 100) if total_scores > 0 else 0
        
        # Position du candidat
        resultats = election.get_resultats()  # Cette méthode utilise déjà les scores
        position = next((i+1 for i, r in enumerate(resultats) if r['candidat'].id == candidat.id), None)
        
        context = {
            'vote': vote,
            'election': election,
            'candidat': candidat,
            'score_candidat': candidat.score,
            'pourcentage_candidat': round(pourcentage, 2),
            'position_candidat': position,
            'total_scores': total_scores,
            'date_vote': vote.date_vote,
        }
        
        return render(request, 'Votes/confirmation_vote.html', context)
        
    except Vote.DoesNotExist:
        messages.error(request, "Vote non trouvé.")
        return redirect('Votes:liste_elections')

@login_required
@electeur_required
def historique_votes(request):
    """Affiche l'historique des votes de l'électeur avec les SCORES"""
    
    # Si c'est un administrateur, afficher tous les votes avec statistiques BASÉES SUR LES SCORES
    if request.user.is_staff:
        votes = Vote.objects.all().select_related('election', 'candidat', 'electeur__user').order_by('-date_vote')
        
        # Pagination
        paginator = Paginator(votes, 50)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        
        # Calculer les statistiques BASÉES SUR LES SCORES
        total_votes = votes.count()
        total_scores = Candidat.objects.aggregate(total=Sum('score'))['total'] or 0
        electeurs_uniques = votes.values('electeur').distinct().count()
        elections_uniques = votes.values('election').distinct().count()
        candidats_uniques = votes.values('candidat').distinct().count()
        
        # Statistiques par élection
        stats_elections = []
        elections_list = Election.objects.all()
        for election in elections_list:
            scores_election = election.get_total_scores()
            votes_election = election.get_total_votes()
            
            stats_elections.append({
                'election': election,
                'scores': scores_election,
                'votes': votes_election,
                'difference': scores_election - votes_election,
            })
        
        context = {
            'page_obj': page_obj,
            'est_administrateur': True,
            'total_votes': total_votes,
            'total_scores': total_scores,
            'electeurs_uniques': electeurs_uniques,
            'elections_uniques': elections_uniques,
            'candidats_uniques': candidats_uniques,
            'stats_elections': stats_elections,
        }
        return render(request, 'Votes/historique_votes.html', context)
    
    # Pour les électeurs normaux
    electeur = request.user.electeur
    votes = Vote.objects.filter(electeur=electeur).select_related('election', 'candidat').order_by('-date_vote')
    
    # Ajouter les scores actuels pour chaque vote
    votes_avec_scores = []
    for vote in votes:
        votes_avec_scores.append({
            'vote': vote,
            'score_actuel': vote.candidat.score,
            'pourcentage_actuel': vote.candidat.get_pourcentage(),
        })
    
    context = {
        'votes_avec_scores': votes_avec_scores,
        'electeur': electeur,
        'est_administrateur': False,
        'total_votes_electeur': votes.count(),
    }
    
    return render(request, 'Votes/historique_votes.html', context)

# ===== PAGES ADMINISTRATION =====

@login_required
@user_passes_test(lambda u: u.is_staff)
def tableau_bord_admin(request):
    """Tableau de bord administratif complet BASÉ SUR LES SCORES"""
    elections = Election.objects.all()
    total_electeurs = Electeur.objects.count()
    total_votes = Vote.objects.count()
    
    # Statistiques BASÉES SUR LES SCORES
    total_scores = Candidat.objects.aggregate(total=Sum('score'))['total'] or 0
    moyenne_score_par_candidat = total_scores / Candidat.objects.count() if Candidat.objects.exists() else 0
    
    # Statistiques des codes
    codes_actifs = CodeAcces.objects.filter(status='actif').count()
    codes_utilises = CodeAcces.objects.filter(status='utilise').count()
    codes_bloques = CodeAcces.objects.filter(status='bloque').count()
    total_codes = CodeAcces.objects.count()
    
    stats_elections = []
    for election in elections:
        total_scores_election = election.get_total_scores()
        total_votes_election = election.get_total_votes()
        participation = election.get_taux_participation()
        candidats_en_tete = election.get_candidats_en_tete()
        second_tour_necessaire = election.verifier_second_tour() if election.status == 'terminee' else False
        
        # Différence entre scores et votes
        difference = total_scores_election - total_votes_election
        
        stats_elections.append({
            'election': election,
            'total_scores': total_scores_election,
            'total_votes': total_votes_election,
            'difference': difference,
            'participation': participation,
            'nombre_candidats': election.get_nombre_candidats(),
            'candidats_en_tete': candidats_en_tete,
            'second_tour_necessaire': second_tour_necessaire,
            'en_second_tour': election.en_second_tour,
        })
    
    # Top 5 candidats avec les plus hauts scores
    top_candidats = Candidat.objects.select_related('election').order_by('-score')[:5]
    
    # Derniers votes
    derniers_votes = Vote.objects.select_related('election', 'candidat', 'electeur__user').order_by('-date_vote')[:10]
    
    context = {
        'stats_elections': stats_elections,
        'total_electeurs': total_electeurs,
        'total_votes': total_votes,
        'total_scores': total_scores,
        'moyenne_score_par_candidat': round(moyenne_score_par_candidat, 2),
        'codes_actifs': codes_actifs,
        'codes_utilises': codes_utilises,
        'codes_bloques': codes_bloques,
        'total_codes': total_codes,
        'top_candidats': top_candidats,
        'derniers_votes': derniers_votes,
    }
    
    return render(request, 'Votes/tableau_bord_admin.html', context)

@login_required
@user_passes_test(lambda u: u.is_staff)
def admin_second_tour(request, election_id):
    """Interface d'administration pour gérer le second tour BASÉ SUR LES SCORES"""
    election = get_object_or_404(Election, id=election_id)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'preparer_second_tour':
            # Préparer le second tour
            if election.preparer_second_tour():
                messages.success(request, "Second tour préparé avec succès.")
            else:
                messages.error(request, "Erreur lors de la préparation du second tour.")
        
        elif action == 'cloturer_second_tour':
            # Clôturer le second tour
            election.status = 'terminee'
            election.save()
            messages.success(request, "Second tour clôturé.")
        
        elif action == 'selectionner_candidats':
            # Sélectionner manuellement les candidats pour le second tour BASÉ SUR LES SCORES
            candidat_ids = request.POST.getlist('candidats')
            candidats = Candidat.objects.filter(id__in=candidat_ids, election=election)
            
            if candidats.count() >= 2:
                election.candidats_second_tour.set(candidats)
                election.en_second_tour = True
                election.status = 'second_tour'
                election.save()
                messages.success(request, f"{candidats.count()} candidats sélectionnés pour le second tour.")
            else:
                messages.error(request, "Sélectionnez au moins 2 candidats pour le second tour.")
        
        elif action == 'reinitialiser_scores_second_tour':
            # Réinitialiser les scores pour le second tour
            for candidat in election.candidats_second_tour.all():
                candidat.reinitialiser_score()
            messages.success(request, "Scores réinitialisés pour le second tour.")
        
        return redirect('Votes:admin_second_tour', election_id=election_id)
    
    # Récupérer les résultats BASÉS SUR LES SCORES
    resultats = []
    candidats = election.candidats.all().annotate(score_actuel=F('score')).order_by('-score_actuel')
    total_scores = sum(c.score_actuel for c in candidats)
    
    for candidat in candidats:
        pourcentage = (candidat.score_actuel / total_scores * 100) if total_scores > 0 else 0
        
        resultats.append({
            'candidat': candidat,
            'score': candidat.score_actuel,
            'pourcentage': round(pourcentage, 2),
            'est_qualifie': candidat.est_qualifie_second_tour(),
        })
    
    # Candidats en tête (pour décision second tour)
    candidats_en_tete = []
    if resultats:
        meilleur_score = resultats[0]['score']
        candidats_en_tete = [r['candidat'] for r in resultats if r['score'] == meilleur_score]
    
    context = {
        'election': election,
        'resultats': resultats,
        'candidats_en_tete': candidats_en_tete,
        'candidats_second_tour': election.candidats_second_tour.all() if election.en_second_tour else [],
        'total_scores': total_scores,
    }
    
    return render(request, 'Votes/admin_second_tour.html', context)

@login_required
@user_passes_test(lambda u: u.is_staff)
def recalculer_scores(request, election_id=None):
    """Recalculer tous les scores pour une élection ou toutes les élections"""
    if election_id:
        election = get_object_or_404(Election, id=election_id)
        candidats = election.candidats.all()
        election_nom = election.nom
    else:
        candidats = Candidat.objects.all()
        election_nom = "toutes les élections"
    
    scores_recalculés = 0
    details = []
    
    for candidat in candidats:
        # Récupérer le nombre réel de votes
        nb_votes_reel = candidat.votes.count()
        
        # Mettre à jour le score si différent
        if candidat.score != nb_votes_reel:
            ancien_score = candidat.score
            candidat.score = nb_votes_reel
            candidat.save(update_fields=['score'])
            scores_recalculés += 1
            
            details.append(f"{candidat.nom_complet()}: {ancien_score} → {nb_votes_reel}")
    
    if scores_recalculés > 0:
        messages.success(
            request, 
            f"Scores recalculés pour {election_nom}. {scores_recalculés} scores mis à jour."
        )
        # Afficher les détails si peu de modifications
        if len(details) <= 10:
            for detail in details:
                messages.info(request, detail)
    else:
        messages.info(request, f"Tous les scores étaient déjà à jour pour {election_nom}.")
    
    if election_id:
        return redirect('Votes:resultats_election', election_id=election_id)
    else:
        return redirect('Votes:tableau_bord_admin')

@login_required
@user_passes_test(lambda u: u.is_staff)
def statistiques_scores(request):
    """Page de statistiques détaillées sur les scores"""
    # Statistiques générales sur les scores
    total_candidats = Candidat.objects.count()
    total_scores = Candidat.objects.aggregate(total=Sum('score'))['total'] or 0
    moyenne_scores = total_scores / total_candidats if total_candidats > 0 else 0
    
    # Distribution des scores
    distribution = Candidat.objects.values('election__nom').annotate(
        total_score=Sum('score'),
        total_candidats=Count('id'),
        moyenne=Avg('score')
    ).order_by('-total_score')
    
    # Top 10 des candidats avec les plus hauts scores
    top_candidats = Candidat.objects.select_related('election').order_by('-score')[:10]
    
    # Candidats avec écart important entre score et votes
    candidats_ecart = Candidat.objects.annotate(
        nb_votes=Count('votes'),
        ecart=F('score') - Count('votes')
    ).filter(Q(ecart__gt=0) | Q(ecart__lt=0)).order_by('-ecart')[:10]
    
    context = {
        'total_candidats': total_candidats,
        'total_scores': total_scores,
        'moyenne_scores': round(moyenne_scores, 2),
        'distribution': distribution,
        'top_candidats': top_candidats,
        'candidats_ecart': candidats_ecart,
    }
    
    return render(request, 'Votes/statistiques_scores.html', context)