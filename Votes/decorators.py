from django.contrib.auth.decorators import user_passes_test
from django.shortcuts import redirect
from django.contrib import messages
from Codes.models import CodeAcces

def electeur_required(view_func):
    """Vérifie que l'utilisateur est un électeur ou un administrateur"""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, "Veuillez vous authentifier pour accéder à cette page.")
            return redirect('Codes:authentification')
        
        # Les administrateurs peuvent accéder à toutes les pages
        if request.user.is_staff:
            return view_func(request, *args, **kwargs)
        
        # Pour les utilisateurs normaux, vérifier qu'ils ont un profil électeur
        if not hasattr(request.user, 'electeur'):
            messages.error(request, "Vous n'avez pas de profil électeur. Veuillez utiliser un code d'accès valide.")
            return redirect('Codes:authentification')
        
        return view_func(request, *args, **kwargs)
    
    return wrapper

def a_pas_vote_required(view_func):
    """Vérifie que l'électeur n'a pas encore voté pour l'élection en cours"""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, "Veuillez vous authentifier pour accéder à cette page.")
            return redirect('Codes:authentification')
        
        # Les administrateurs peuvent toujours accéder
        if request.user.is_staff:
            return view_func(request, *args, **kwargs)
        
        # Vérifier si les votes sont coupés
        if CodeAcces.votes_sont_coupes():
            messages.error(request, "❌ Les votes sont actuellement coupés. Vous ne pouvez plus voter.")
            return redirect('Votes:liste_elections')
        
        # Pour les électeurs, vérifier qu'ils n'ont pas déjà voté
        if not hasattr(request.user, 'electeur'):
            messages.error(request, "Vous n'êtes pas un électeur.")
            return redirect('Codes:authentification')
        
        election_id = kwargs.get('election_id')
        if election_id:
            from .models import Election
            try:
                election = Election.objects.get(id=election_id)
                if request.user.electeur.a_deja_vote(election):
                    messages.error(request, "Vous avez déjà voté pour cette élection.")
                    return redirect('Votes:liste_elections')
            except Election.DoesNotExist:
                messages.error(request, "Élection non trouvée.")
                return redirect('Votes:liste_elections')
        
        return view_func(request, *args, **kwargs)
    
    return wrapper