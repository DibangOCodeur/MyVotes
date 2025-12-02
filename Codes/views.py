from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password
from django.contrib import messages
from django.views.decorators.csrf import csrf_protect
import secrets
import string
from .models import CodeAcces
from Votes.models import Electeur
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse, HttpResponse
import openpyxl
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font, PatternFill, Alignment
import tempfile
import os
from django.utils import timezone



def generer_mot_de_passe(longueur=12):
    """Génère un mot de passe aléatoire"""
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(longueur))

def get_client_ip(request):
    """Récupère l'adresse IP du client"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

@csrf_protect
def authentifier_par_code(request):
    """Vue d'authentification par code unique"""
    if request.user.is_authenticated:
        return redirect('Votes:accueil')
    
    if request.method == 'POST':
        code = request.POST.get('code', '').strip().upper()
        
        if not code:
            messages.error(request, "Veuillez entrer un code.")
            return render(request, 'Codes/authentification.html')
        
        try:
            code_acces = CodeAcces.objects.get(code=code)
            
            # Vérifier si le code est déjà utilisé
            if code_acces.status == 'utilise':
                # Permettre la connexion pour voir les résultats
                try:
                    electeur = Electeur.objects.get(code_acces=code_acces)
                    user = electeur.user
                    login(request, user)
                    messages.info(request, "Bienvenue ! Vous pouvez consulter les résultats des élections.")
                    return redirect('Votes:accueil')
                except Electeur.DoesNotExist:
                    messages.error(request, "Code invalide.")
                    return render(request, 'Codes/authentification.html')
            
            # Vérifier si le code est bloqué
            if code_acces.status == 'bloque':
                messages.error(request, "Ce code est bloqué.")
                return render(request, 'Codes/authentification.html')
            
            # Vérifier si le code est valide
            if not code_acces.est_valide():
                messages.error(request, "Code invalide ou expiré.")
                return render(request, 'Codes/authentification.html')
            
            # Vérifier si un électeur existe déjà pour ce code
            try:
                electeur = Electeur.objects.get(code_acces=code_acces)
                user = electeur.user
                
                # Connecter l'utilisateur existant
                login(request, user)
                messages.success(request, "Authentification réussie !")
                return redirect('Votes:accueil')
                
            except Electeur.DoesNotExist:
                # Créer un nouvel utilisateur et électeur AUTOMATIQUEMENT
                username = f"electeur_{code}"
                password = generer_mot_de_passe()
                
                # Vérifier si le nom d'utilisateur existe déjà
                if User.objects.filter(username=username).exists():
                    username = f"electeur_{code}_{secrets.randbelow(1000)}"
                
                # Créer l'utilisateur
                user = User.objects.create_user(
                    username=username,
                    password=password,
                    is_active=True,
                    is_staff=False,
                    is_superuser=False
                )
                
                # Créer le profil électeur
                electeur = Electeur.objects.create(
                    user=user,
                    code_acces=code_acces,
                    ip_inscription=get_client_ip(request)
                )
                
                # Connecter l'utilisateur
                user = authenticate(username=username, password=password)
                if user:
                    login(request, user)
                
                messages.success(request, "Compte créé et authentification réussie ! Vous pouvez maintenant voter.")
                return redirect('Votes:accueil')
            
        except CodeAcces.DoesNotExist:
            messages.error(request, "Code invalide. Vérifiez et réessayez.")
            return render(request, 'Codes/authentification.html')
        except Exception as e:
            messages.error(request, f"Erreur lors de l'authentification : {str(e)}")
            return render(request, 'Codes/authentification.html')
    
    return render(request, 'Codes/authentification.html')


def deconnexion(request):
    """Vue de déconnexion avec nettoyage des messages"""
    # Sauvegarder les messages actuels si nécessaire
    messages_storage = messages.get_messages(request)
    
    # Déconnecter l'utilisateur
    logout(request)
    
    # Nettoyer TOUS les messages existants
    list(messages_storage)  # Cette ligne vide la liste des messages
    
    # Ajouter seulement le message de déconnexion
    messages.success(request, "Vous avez été déconnecté avec succès.")
    
    return redirect('Codes:authentification')
    

from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse

@staff_member_required
def tableau_controle(request):
    """Tableau de contrôle pour l'administration des votes"""
    stats = {
        'total_codes': CodeAcces.objects.count(),
        'codes_actifs': CodeAcces.objects.filter(status='actif').count(),
        'codes_inactifs': CodeAcces.objects.filter(status='inactif').count(),
        'codes_utilises': CodeAcces.objects.filter(status='utilise').count(),
        'codes_bloques': CodeAcces.objects.filter(status='bloque').count(),
    }
    
    context = {
        'stats': stats,
        'title': 'Tableau de contrôle des votes'
    }
    return render(request, 'Codes/tableau_controle.html', context)

@staff_member_required
def couper_votes(request):
    """Vue pour couper tous les votes sans désactiver les codes"""
    if request.method == 'POST':
        try:
            # Couper les votes sans désactiver les codes
            codes_actifs = CodeAcces.couper_tous_les_votes()
            
            messages.success(
                request, 
                f"✅ Votes coupés avec succès ! {codes_actifs} codes restent actifs mais les votes sont désactivés."
            )
            return redirect('Codes:tableau_controle')
            
        except Exception as e:
            messages.error(request, f"❌ Erreur lors de la coupure des votes : {str(e)}")
    
    # Afficher la page de confirmation
    stats = {
        'codes_actifs': CodeAcces.objects.filter(status='actif').count(),
        'codes_utilises': CodeAcces.objects.filter(status='utilise').count(),
        'total_codes': CodeAcces.objects.count(),
    }
    
    context = {
        'stats': stats,
        'title': 'Couper les votes'
    }
    return render(request, 'Codes/couper_votes.html', context)

@staff_member_required
def bloquer_codes_utilises(request):
    """Vue pour bloquer définitivement tous les codes déjà utilisés"""
    if request.method == 'POST':
        try:
            # Bloquer tous les codes avec statut 'utilise'
            codes_utilises = CodeAcces.objects.filter(status='utilise')
            count_bloques = codes_utilises.count()
            
            # Mettre à jour le statut
            codes_utilises.update(status='bloque')
            
            messages.success(
                request, 
                f"✅ {count_bloques} codes utilisés ont été bloqués définitivement."
            )
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f"{count_bloques} codes utilisés bloqués",
                    'count': count_bloques
                })
            
            return redirect('Codes:tableau_controle')
            
        except Exception as e:
            error_msg = f"Erreur lors du blocage des codes : {str(e)}"
            messages.error(request, error_msg)
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': error_msg
                }, status=500)
            
            return redirect('Codes:tableau_controle')
    
    # Si méthode GET, afficher la page de confirmation
    stats = {
        'codes_utilises': CodeAcces.objects.filter(status='utilise').count(),
        'codes_bloques': CodeAcces.objects.filter(status='bloque').count(),
        'total_codes': CodeAcces.objects.count(),
    }
    
    context = {
        'stats': stats,
        'title': 'Bloquer les codes utilisés'
    }
    return render(request, 'Codes/bloquer_codes_utilises.html', context)



# ======================================================
# VUES DE GENERATION ET D'EXPORT DES CODES UNIQUE
# ======================================================


@staff_member_required
def generer_8000_codes(request):
    """Vue pour générer les 8000 codes avec affichage en temps réel"""
    if request.method == 'POST':
        try:
            # Générer les codes
            codes_crees = CodeAcces.generer_codes_pour_election(quantite=8000, longueur=10)
            
            messages.success(
                request, 
                f"✅ {len(codes_crees)} codes générés avec succès !"
            )
            
            # Rediriger vers la page d'affichage des codes
            return redirect('Codes:afficher_codes')
            
        except Exception as e:
            messages.error(request, f"❌ Erreur lors de la génération : {str(e)}")
            return redirect('Codes:tableau_controle')
    
    # Afficher la page de confirmation
    stats = {
        'total_codes': CodeAcces.objects.count(),
        'codes_actifs': CodeAcces.objects.filter(status='actif').count(),
        'codes_inactifs': CodeAcces.objects.filter(status='inactif').count(),
    }
    
    context = {
        'stats': stats,
        'title': 'Générer 8000 codes'
    }
    return render(request, 'Codes/generer_8000_codes.html', context)

@staff_member_required
def afficher_codes(request):
    """Affiche tous les codes dans un tableau avec pagination"""
    # Récupérer tous les codes
    codes_list = CodeAcces.objects.all().order_by('-date_creation')
    
    # Pagination - afficher 100 codes par page
    from django.core.paginator import Paginator
    paginator = Paginator(codes_list, 100)
    
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Statistiques
    stats = {
        'total_codes': CodeAcces.objects.count(),
        'codes_actifs': CodeAcces.objects.filter(status='actif').count(),
        'codes_utilises': CodeAcces.objects.filter(status='utilise').count(),
        'codes_inactifs': CodeAcces.objects.filter(status='inactif').count(),
        'codes_bloques': CodeAcces.objects.filter(status='bloque').count(),
    }
    
    context = {
        'page_obj': page_obj,
        'stats': stats,
        'title': 'Liste des codes générés'
    }
    return render(request, 'Codes/afficher_codes.html', context)

@staff_member_required
def exporter_codes_excel(request):
    """Exporte tous les codes vers un fichier Excel"""
    try:
        # Récupérer tous les codes
        codes = CodeAcces.objects.all().order_by('-date_creation')
        
        # Créer un nouveau workbook
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Codes d'Accès"
        
        # Styles pour l'en-tête
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        center_aligned = Alignment(horizontal="center")
        
        # En-têtes
        headers = ['Code', 'Statut', 'Date Création', 'Date Utilisation', 'Utilisé par', 'IP Utilisation']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center_aligned
        
        # Données
        for row, code in enumerate(codes, 2):
            ws.cell(row=row, column=1, value=code.code)
            ws.cell(row=row, column=2, value=code.get_status_display())
            ws.cell(row=row, column=3, value=code.date_creation.strftime('%d/%m/%Y %H:%M') if code.date_creation else '')
            ws.cell(row=row, column=4, value=code.date_utilisation.strftime('%d/%m/%Y %H:%M') if code.date_utilisation else '')
            ws.cell(row=row, column=5, value=str(code.utilise_par) if code.utilise_par else '')
            ws.cell(row=row, column=6, value=code.ip_utilisation or '')
        
        # Ajuster la largeur des colonnes
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = (max_length + 2)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # Créer une réponse HTTP avec le fichier Excel
        from django.http import HttpResponse
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="codes_acces_{timezone.now().strftime("%Y%m%d_%H%M")}.xlsx"'
        
        # Sauvegarder dans la réponse
        wb.save(response)
        
        return response
        
    except Exception as e:
        messages.error(request, f"❌ Erreur lors de l'export : {str(e)}")
        return redirect('Codes:afficher_codes')

@staff_member_required
def exporter_codes_utilises_excel(request):
    """Exporte seulement les codes utilisés vers Excel"""
    try:
        codes_utilises = CodeAcces.objects.filter(status='utilise').order_by('-date_utilisation')
        
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Codes Utilisés"
        
        # Styles
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        
        # En-têtes
        headers = ['Code', 'Date Création', 'Date Utilisation', 'Utilisé par', 'IP Utilisation']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
        
        # Données
        for row, code in enumerate(codes_utilises, 2):
            ws.cell(row=row, column=1, value=code.code)
            ws.cell(row=row, column=2, value=code.date_creation.strftime('%d/%m/%Y %H:%M') if code.date_creation else '')
            ws.cell(row=row, column=3, value=code.date_utilisation.strftime('%d/%m/%Y %H:%M') if code.date_utilisation else '')
            ws.cell(row=row, column=4, value=str(code.utilise_par) if code.utilise_par else '')
            ws.cell(row=row, column=5, value=code.ip_utilisation or '')
        
        # Ajuster les colonnes
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = (max_length + 2)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="codes_utilises_{timezone.now().strftime("%Y%m%d_%H%M")}.xlsx"'
        
        wb.save(response)
        return response
        
    except Exception as e:
        messages.error(request, f"❌ Erreur lors de l'export : {str(e)}")
        return redirect('Codes:afficher_codes')