# Votes/admin.py
from django.contrib import admin
from django.contrib.admin import AdminSite
from django.utils import timezone
from django.utils.html import format_html
from django.urls import reverse
from django.db.models import Count, Sum, F, Q
from django.contrib.admin import DateFieldListFilter
from django.http import HttpResponseRedirect
from django.contrib import messages
from django.utils.safestring import mark_safe

from .models import Electeur, Election, Candidat, Vote
from Codes.models import CodeAcces

# ===== ADMIN PERSONNALISÉ =====

class VotesAdminSite(AdminSite):
    site_header = "Administration du Système de Vote"
    site_title = "Système de Vote"
    index_title = "Tableau de Bord"

admin_site = VotesAdminSite(name='votes_admin')

# ===== FILTRES PERSONNALISÉS =====

class StatutElecteurFilter(admin.SimpleListFilter):
    title = 'Statut'
    parameter_name = 'statut'

    def lookups(self, request, model_admin):
        return [
            ('inscrit', 'Inscrits'),
            ('a_vote', 'A voté'),
        ]

    def queryset(self, request, queryset):
        if self.value() == 'inscrit':
            return queryset.filter(statut='inscrit')
        if self.value() == 'a_vote':
            return queryset.filter(statut='a_vote')
        return queryset

class StatutElectionFilter(admin.SimpleListFilter):
    title = 'Statut'
    parameter_name = 'status'

    def lookups(self, request, model_admin):
        return [
            ('preparation', 'En préparation'),
            ('active', 'Active'),
            ('terminee', 'Terminée'),
            ('second_tour', 'Second tour'),
            ('annulee', 'Annulée'),
        ]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(status=self.value())
        return queryset

class CandidatElectionFilter(admin.SimpleListFilter):
    title = 'Élection'
    parameter_name = 'election'

    def lookups(self, request, model_admin):
        elections = Election.objects.all()
        return [(e.id, e.nom) for e in elections]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(election_id=self.value())
        return queryset

# ===== ACTIONS ADMIN =====

def marquer_comme_terminee(modeladmin, request, queryset):
    for election in queryset:
        election.status = 'terminee'
        election.save()
        # Vérifier si un second tour est nécessaire
        if election.verifier_second_tour():
            messages.info(request, f"Second tour nécessaire pour l'élection '{election.nom}'")
marquer_comme_terminee.short_description = "Marquer comme terminée"

def activer_election(modeladmin, request, queryset):
    queryset.update(status='active')
activer_election.short_description = "Activer les élections sélectionnées"

def preparer_second_tour(modeladmin, request, queryset):
    for election in queryset:
        if election.preparer_second_tour():
            messages.success(request, f"Second tour préparé pour '{election.nom}'")
        else:
            messages.error(request, f"Impossible de préparer le second tour pour '{election.nom}'")
preparer_second_tour.short_description = "Préparer le second tour"

def recalculer_scores(modeladmin, request, queryset):
    for candidat in queryset:
        nb_votes = candidat.votes.count()
        if candidat.score != nb_votes:
            candidat.score = nb_votes
            candidat.save(update_fields=['score'])
    messages.success(request, "Scores recalculés avec succès")
recalculer_scores.short_description = "Recalculer les scores"

def reinitialiser_scores(modeladmin, request, queryset):
    queryset.update(score=0)
    messages.success(request, "Scores réinitialisés à 0")
reinitialiser_scores.short_description = "Réinitialiser les scores à 0"

def exporter_votes_csv(modeladmin, request, queryset):
    import csv
    from django.http import HttpResponse
    from io import StringIO
    
    # Créer un fichier CSV en mémoire
    csvfile = StringIO()
    writer = csv.writer(csvfile)
    
    # Écrire l'en-tête
    writer.writerow(['ID', 'Élection', 'Candidat', 'Électeur', 'Date', 'IP', 'ID Anonyme'])
    
    for vote in queryset:
        writer.writerow([
            vote.id,
            vote.election.nom,
            str(vote.candidat),
            vote.electeur.user.username,
            vote.date_vote.strftime('%Y-%m-%d %H:%M:%S'),
            vote.ip_vote,
            vote.anonyme_id
        ])
    
    # Créer la réponse HTTP
    response = HttpResponse(csvfile.getvalue(), content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="votes_export.csv"'
    return response
exporter_votes_csv.short_description = "Exporter les votes sélectionnés en CSV"

def generer_rapport_participation(modeladmin, request, queryset):
    from django.http import HttpResponse
    from io import StringIO
    import csv
    
    csvfile = StringIO()
    writer = csv.writer(csvfile)
    
    # En-tête du rapport
    writer.writerow(['Élection', 'Date début', 'Date fin', 'Statut', 
                     'Candidats', 'Votes totaux', 'Scores totaux', 
                     'Participation %', 'Second tour'])
    
    for election in queryset:
        total_votes = election.get_total_votes()
        total_scores = election.get_total_scores()
        participation = election.get_taux_participation()
        
        writer.writerow([
            election.nom,
            election.date_debut.strftime('%Y-%m-%d %H:%M'),
            election.date_fin.strftime('%Y-%m-%d %H:%M'),
            election.get_status_display(),
            election.get_nombre_candidats(),
            total_votes,
            total_scores,
            f"{participation}%",
            "Oui" if election.en_second_tour else "Non"
        ])
    
    response = HttpResponse(csvfile.getvalue(), content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="rapport_participation.csv"'
    return response
generer_rapport_participation.short_description = "Générer rapport de participation"

# ===== INLINES =====

class CandidatInline(admin.TabularInline):
    model = Candidat
    extra = 0
    fields = ('nom', 'prenom', 'score', 'get_nb_votes', 'get_pourcentage')
    readonly_fields = ('score', 'get_nb_votes', 'get_pourcentage')
    ordering = ['ordre_affichage']
    
    def get_nb_votes(self, obj):
        return obj.get_nb_votes()
    get_nb_votes.short_description = 'Votes'
    
    def get_pourcentage(self, obj):
        return f"{obj.get_pourcentage()}%"
    get_pourcentage.short_description = '%'

class VoteInline(admin.TabularInline):
    model = Vote
    extra = 0
    fields = ('candidat', 'electeur', 'date_vote', 'ip_vote')
    readonly_fields = ('date_vote', 'ip_vote')
    can_delete = False
    
    def has_add_permission(self, request, obj):
        return False

# ===== MODEL ADMINS =====

@admin.register(Electeur, site=admin_site)
class ElecteurAdmin(admin.ModelAdmin):
    list_display = ('user', 'code_acces', 'statut', 'date_inscription', 'date_vote', 'a_vote')
    list_filter = (StatutElecteurFilter, 'date_inscription', 'code_acces__status')
    search_fields = ('user__username', 'user__email', 'code_acces__code')
    readonly_fields = ('date_inscription', 'date_vote', 'ip_inscription', 'user_info', 'code_info')
    fieldsets = (
        ('Informations Utilisateur', {
            'fields': ('user', 'user_info')
        }),
        ('Code d\'Accès', {
            'fields': ('code_acces', 'code_info')
        }),
        ('Statut', {
            'fields': ('statut', 'date_inscription', 'date_vote', 'ip_inscription')
        }),
    )
    
    def user_info(self, obj):
        if obj.user:
            url = reverse('admin:auth_user_change', args=[obj.user.id])
            return format_html('<a href="{}">Voir le profil utilisateur</a>', url)
        return "-"
    user_info.short_description = "Profil utilisateur"
    
    def code_info(self, obj):
        if obj.code_acces:
            url = reverse('admin:Codes_codeacces_change', args=[obj.code_acces.id])
            return format_html('<a href="{}">Voir le code d\'accès</a>', url)
        return "-"
    code_info.short_description = "Code d'accès"
    
    def a_vote(self, obj):
        return obj.statut == 'a_vote'
    a_vote.boolean = True
    a_vote.short_description = 'A voté'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('user', 'code_acces')

@admin.register(Election, site=admin_site)
class ElectionAdmin(admin.ModelAdmin):
    list_display = ('nom', 'status', 'date_debut', 'date_fin', 'nb_candidats', 
                   'total_votes', 'total_scores', 'participation', 'second_tour', 
                   'est_en_cours', 'gagnant')
    list_filter = (StatutElectionFilter, ('date_debut', DateFieldListFilter))
    search_fields = ('nom', 'description')
    readonly_fields = ('date_creation', 'resultats_display', 'stats_display', 
                      'candidats_second_tour_display', 'en_second_tour')
    fieldsets = (
        ('Informations Générales', {
            'fields': ('nom', 'description', 'status')
        }),
        ('Dates', {
            'fields': ('date_debut', 'date_fin', 'date_creation')
        }),
        ('Second Tour', {
            'fields': ('en_second_tour', 'candidats_second_tour', 'candidats_second_tour_display')
        }),
        ('Résultats', {
            'fields': ('resultats_display', 'stats_display'),
            'classes': ('collapse',)
        }),
    )
    filter_horizontal = ('candidats_second_tour',)
    inlines = [CandidatInline]
    actions = [marquer_comme_terminee, activer_election, preparer_second_tour, 
               generer_rapport_participation]
    
    def nb_candidats(self, obj):
        return obj.get_nombre_candidats()
    nb_candidats.short_description = 'Candidats'
    
    def total_votes(self, obj):
        return obj.get_total_votes()
    total_votes.short_description = 'Votes'
    
    def total_scores(self, obj):
        return obj.get_total_scores()
    total_scores.short_description = 'Scores'
    
    def participation(self, obj):
        return f"{obj.get_taux_participation()}%"
    participation.short_description = 'Participation'
    
    def second_tour(self, obj):
        return obj.en_second_tour
    second_tour.boolean = True
    second_tour.short_description = '2nd tour'
    
    def est_en_cours(self, obj):
        return obj.est_en_cours()
    est_en_cours.boolean = True
    est_en_cours.short_description = 'En cours'
    
    def gagnant(self, obj):
        gagnant = obj.get_candidat_gagnant()
        if gagnant:
            url = reverse('admin:Votes_candidat_change', args=[gagnant.id])
            return format_html('<a href="{}">{}</a>', url, str(gagnant))
        return "-"
    gagnant.short_description = 'Gagnant'
    
    def resultats_display(self, obj):
        resultats = obj.get_resultats()
        if not resultats:
            return "Aucun résultat disponible"
        
        html = '<table class="table" style="width:100%;">'
        html += '<thead><tr><th>Position</th><th>Candidat</th><th>Score</th><th>%</th></tr></thead>'
        html += '<tbody>'
        
        for i, resultat in enumerate(resultats, 1):
            candidat = resultat['candidat']
            url = reverse('admin:Votes_candidat_change', args=[candidat.id])
            html += f'''
                <tr>
                    <td>{i}</td>
                    <td><a href="{url}">{candidat}</a></td>
                    <td>{resultat['score']}</td>
                    <td>{resultat['pourcentage']}%</td>
                </tr>
            '''
        
        html += '</tbody></table>'
        
        # Ajouter les candidats en tête
        candidats_en_tete = obj.get_candidats_en_tete()
        if len(candidats_en_tete) > 1:
            html += '<div class="alert alert-warning">'
            html += f'<strong>Égalité !</strong> {len(candidats_en_tete)} candidats sont en tête avec le même score.'
            html += '</div>'
        
        return mark_safe(html)
    resultats_display.short_description = 'Résultats détaillés'
    
    def stats_display(self, obj):
        stats = []
        stats.append(f"Total votes: {obj.get_total_votes()}")
        stats.append(f"Total scores: {obj.get_total_scores()}")
        stats.append(f"Taux participation: {obj.get_taux_participation()}%")
        
        # Vérifier si un second tour est nécessaire
        if obj.status == 'terminee':
            second_tour_necessaire = obj.verifier_second_tour()
            if second_tour_necessaire:
                stats.append("<strong>Second tour nécessaire</strong>")
        
        return mark_safe('<br>'.join(stats))
    stats_display.short_description = 'Statistiques'
    
    def candidats_second_tour_display(self, obj):
        if not obj.en_second_tour:
            return "Pas de second tour"
        
        candidats = obj.candidats_second_tour.all()
        if not candidats:
            return "Aucun candidat sélectionné"
        
        html = '<ul>'
        for candidat in candidats:
            url = reverse('admin:Votes_candidat_change', args=[candidat.id])
            html += f'<li><a href="{url}">{candidat}</a> (Score: {candidat.score})</li>'
        html += '</ul>'
        return mark_safe(html)
    candidats_second_tour_display.short_description = 'Candidats qualifiés'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.prefetch_related('candidats', 'candidats_second_tour')
    
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        
        # Si l'élection est marquée comme en second tour, vérifier qu'il y a des candidats
        if obj.en_second_tour and not obj.candidats_second_tour.exists():
            messages.warning(request, 
                "L'élection est marquée comme second tour mais aucun candidat n'est sélectionné. "
                "Veuillez sélectionner les candidats qualifiés."
            )

# Votes/admin.py - Correction du problème list_editable/list_display

@admin.register(Candidat, site=admin_site)
class CandidatAdmin(admin.ModelAdmin):
    # Ajouter 'ordre_affichage' dans list_display
    list_display = ('nom_complet', 'election', 'score', 'nb_votes', 'pourcentage', 
                   'position', 'qualifie_second_tour', 'ordre_affichage')  # Ajouté ici
    list_filter = (CandidatElectionFilter, 'election__en_second_tour')
    search_fields = ('nom', 'prenom', 'slogant', 'description')
    readonly_fields = ('stats_display', 'votes_list', 'qualifie_second_tour')
    fieldsets = (
        ('Informations', {
            'fields': ('election', 'nom', 'prenom', 'slogant', 'description', 'photo')
        }),
        ('Affichage', {
            'fields': ('ordre_affichage',)
        }),
        ('Scores et Votes', {
            'fields': ('score', 'stats_display', 'votes_list')
        }),
    )
    list_editable = ('score', 'ordre_affichage')
    actions = [recalculer_scores, reinitialiser_scores]
    
    def nb_votes(self, obj):
        return obj.get_nb_votes()
    nb_votes.short_description = 'Votes'
    
    def pourcentage(self, obj):
        return f"{obj.get_pourcentage()}%"
    pourcentage.short_description = '%'
    
    def position(self, obj):
        pos = obj.get_position()
        if pos == 1:
            return format_html('<span style="color: gold; font-weight: bold;">1er</span>')
        elif pos == 2:
            return format_html('<span style="color: silver; font-weight: bold;">2ème</span>')
        elif pos == 3:
            return format_html('<span style="color: #cd7f32; font-weight: bold;">3ème</span>')
        return pos
    position.short_description = 'Position'
    
    def qualifie_second_tour(self, obj):
        return obj.est_qualifie_second_tour()
    qualifie_second_tour.boolean = True
    qualifie_second_tour.short_description = '2nd tour'
    
    def stats_display(self, obj):
        stats = []
        stats.append(f"Score actuel: {obj.score}")
        stats.append(f"Nombre de votes: {obj.get_nb_votes()}")
        stats.append(f"Pourcentage: {obj.get_pourcentage()}%")
        stats.append(f"Position: {obj.get_position()}")
        
        # Vérifier la cohérence score/votes
        if obj.score != obj.get_nb_votes():
            stats.append('<span style="color: red;">Attention: score et votes ne correspondent pas!</span>')
        
        return mark_safe('<br>'.join(stats))
    stats_display.short_description = 'Statistiques'
    
    def votes_list(self, obj):
        votes = obj.votes.all()[:10]  # Limiter à 10 votes pour l'affichage
        if not votes:
            return "Aucun vote"
        
        html = '<table class="table" style="width:100%; font-size: 12px;">'
        html += '<thead><tr><th>Électeur</th><th>Date</th><th>IP</th></tr></thead>'
        html += '<tbody>'
        
        for vote in votes:
            html += f'''
                <tr>
                    <td>{vote.electeur.user.username}</td>
                    <td>{vote.date_vote.strftime("%Y-%m-%d %H:%M")}</td>
                    <td>{vote.ip_vote}</td>
                </tr>
            '''
        
        html += '</tbody></table>'
        
        if obj.votes.count() > 10:
            html += f'<p>... et {obj.votes.count() - 10} autres votes</p>'
        
        return mark_safe(html)
    votes_list.short_description = 'Derniers votes'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('election').prefetch_related('votes')
    
    def save_model(self, request, obj, form, change):
        # Si c'est une création, initialiser le score
        if not change:
            obj.score = 0
        
        super().save_model(request, obj, form, change)

@admin.register(Vote, site=admin_site)
class VoteAdmin(admin.ModelAdmin):
    list_display = ('anonyme_id', 'election', 'candidat', 'electeur', 'date_vote', 'ip_vote')
    list_filter = ('election', 'candidat', ('date_vote', DateFieldListFilter))
    search_fields = ('anonyme_id', 'electeur__user__username', 'ip_vote', 
                    'candidat__nom', 'candidat__prenom')
    readonly_fields = ('date_vote', 'ip_vote', 'anonyme_id', 'details_vote')
    fieldsets = (
        ('Informations Générales', {
            'fields': ('anonyme_id', 'details_vote')
        }),
        ('Vote', {
            'fields': ('election', 'candidat', 'electeur')
        }),
        ('Métadonnées', {
            'fields': ('date_vote', 'ip_vote')
        }),
    )
    actions = [exporter_votes_csv]
    
    def details_vote(self, obj):
        details = []
        details.append(f"Élection: {obj.election.nom}")
        details.append(f"Candidat: {obj.candidat.nom_complet()}")
        details.append(f"Électeur: {obj.electeur.user.username}")
        details.append(f"Date: {obj.date_vote.strftime('%Y-%m-%d %H:%M:%S')}")
        details.append(f"IP: {obj.ip_vote}")
        return mark_safe('<br>'.join(details))
    details_vote.short_description = 'Détails'
    
    def has_add_permission(self, request):
        # Empêcher l'ajout manuel de votes
        return False
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('election', 'candidat', 'electeur__user')

# ===== PANEL D'ADMINISTRATION PERSONNALISÉ =====

class DashboardAdmin(admin.ModelAdmin):
    def changelist_view(self, request, extra_context=None):
        # Récupérer les statistiques
        total_elections = Election.objects.count()
        elections_actives = Election.objects.filter(status='active').count()
        elections_terminees = Election.objects.filter(status='terminee').count()
        elections_second_tour = Election.objects.filter(status='second_tour').count()
        
        total_electeurs = Electeur.objects.count()
        electeurs_inscrits = Electeur.objects.filter(statut='inscrit').count()
        electeurs_a_vote = Electeur.objects.filter(statut='a_vote').count()
        
        total_candidats = Candidat.objects.count()
        total_votes = Vote.objects.count()
        total_scores = Candidat.objects.aggregate(total=Sum('score'))['total'] or 0
        
        # Codes d'accès
        total_codes = CodeAcces.objects.count()
        codes_actifs = CodeAcces.objects.filter(status='actif').count()
        codes_utilises = CodeAcces.objects.filter(status='utilise').count()
        
        # Élections récentes
        elections_recentes = Election.objects.all().order_by('-date_creation')[:5]
        
        # Votes récents
        votes_recents = Vote.objects.all().select_related(
            'election', 'candidat', 'electeur__user'
        ).order_by('-date_vote')[:10]
        
        extra_context = extra_context or {}
        extra_context.update({
            'total_elections': total_elections,
            'elections_actives': elections_actives,
            'elections_terminees': elections_terminees,
            'elections_second_tour': elections_second_tour,
            'total_electeurs': total_electeurs,
            'electeurs_inscrits': electeurs_inscrits,
            'electeurs_a_vote': electeurs_a_vote,
            'total_candidats': total_candidats,
            'total_votes': total_votes,
            'total_scores': total_scores,
            'total_codes': total_codes,
            'codes_actifs': codes_actifs,
            'codes_utilises': codes_utilises,
            'elections_recentes': elections_recentes,
            'votes_recents': votes_recents,
        })
        
        return super().changelist_view(request, extra_context)

# Enregistrer les modèles sur l'admin par défaut aussi (pour compatibilité)
admin.site.register(Electeur, ElecteurAdmin)
admin.site.register(Election, ElectionAdmin)
admin.site.register(Candidat, CandidatAdmin)
admin.site.register(Vote, VoteAdmin)