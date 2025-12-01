# Votes/admin.py
from django.contrib import admin
from .models import Election, Candidat, Vote, Electeur

class CandidatInline(admin.TabularInline):
    model = Candidat
    extra = 1
    fields = ['nom', 'prenom', 'slogant', 'ordre_affichage', 'photo']

@admin.register(Electeur)
class ElecteurAdmin(admin.ModelAdmin):
    list_display = ['user', 'code_acces', 'statut', 'date_inscription', 'date_vote']
    list_filter = ['statut', 'date_inscription']
    search_fields = ['user__username', 'code_acces__code']
    readonly_fields = ['date_inscription']
    actions = ['reinitialiser_statut']
    
    def reinitialiser_statut(self, request, queryset):
        updated = queryset.update(statut='inscrit', date_vote=None)
        self.message_user(request, f"{updated} électeurs réinitialisés avec succès.")
    reinitialiser_statut.short_description = "Réinitialiser le statut des électeurs sélectionnés"

@admin.register(Election)
class ElectionAdmin(admin.ModelAdmin):
    list_display = ['nom', 'date_debut', 'date_fin', 'status', 'est_en_cours', 'get_total_votes']
    list_filter = ['status', 'date_debut', 'date_fin']
    search_fields = ['nom', 'description']
    readonly_fields = ['date_creation']
    inlines = [CandidatInline]
    actions = ['activer_elections', 'terminer_elections']
    
    def est_en_cours(self, obj):
        return obj.est_en_cours()
    est_en_cours.boolean = True
    est_en_cours.short_description = "En cours"
    
    def get_total_votes(self, obj):
        return obj.get_total_votes()
    get_total_votes.short_description = "Total Votes"
    
    def activer_elections(self, request, queryset):
        updated = queryset.update(status='active')
        self.message_user(request, f"{updated} élections activées avec succès.")
    activer_elections.short_description = "Activer les élections sélectionnées"
    
    def terminer_elections(self, request, queryset):
        updated = queryset.update(status='terminee')
        self.message_user(request, f"{updated} élections terminées avec succès.")
    terminer_elections.short_description = "Terminer les élections sélectionnées"

@admin.register(Candidat)
class CandidatAdmin(admin.ModelAdmin):
    list_display = ['nom_complet', 'slogant', 'election', 'ordre_affichage', 'get_nb_votes']
    list_filter = ['election']
    search_fields = ['nom', 'prenom', 'slogant']
    
    def nom_complet(self, obj):
        return obj.nom_complet()
    nom_complet.short_description = "Nom complet"
    
    def get_nb_votes(self, obj):
        return obj.get_nb_votes()
    get_nb_votes.short_description = "Nombre de votes"

@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ['anonyme_id', 'election', 'candidat', 'electeur', 'date_vote', 'ip_vote']
    list_filter = ['election', 'date_vote']
    search_fields = ['anonyme_id', 'electeur__user__username', 'candidat__nom']
    readonly_fields = ['date_vote', 'ip_vote', 'anonyme_id']
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False