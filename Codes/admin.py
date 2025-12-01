# Codes/admin.py
from django.contrib import admin
from django.http import HttpResponseRedirect
from django.urls import path
from django.shortcuts import render
from django.contrib import messages
from .models import CodeAcces

@admin.register(CodeAcces)
class CodeAccesAdmin(admin.ModelAdmin):
    list_display = ['code', 'status', 'date_creation', 'date_utilisation', 'utilise_par']
    list_filter = ['status', 'date_creation', 'date_utilisation']
    search_fields = ['code', 'utilise_par__username']
    readonly_fields = ['date_creation', 'date_utilisation']
    actions = ['activer_codes', 'desactiver_codes', 'generer_8000_codes']
    
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                'generer-codes/',
                self.admin_site.admin_view(self.generer_codes_view),
                name='codes_codeacces_generer_codes',
            ),
        ]
        return custom_urls + urls
    
    def generer_codes_view(self, request):
        """Vue pour générer des codes en masse"""
        if request.method == 'POST':
            quantite = int(request.POST.get('quantite', 8000))
            longueur = int(request.POST.get('longueur', 10))
            statut = request.POST.get('statut', 'actif')
            
            try:
                codes_generes = CodeAcces.objects.generer_codes_automatiques(
                    quantite=quantite,
                    longueur=longueur,
                    statut_initial=statut
                )
                messages.success(
                    request, 
                    f"{len(codes_generes)} codes générés avec succès avec le statut '{statut}' !"
                )
                return HttpResponseRedirect('../')
            except Exception as e:
                messages.error(request, f"Erreur lors de la génération : {str(e)}")
        
        context = {
            'title': 'Générer des codes automatiquement',
            **self.admin_site.each_context(request),
        }
        return render(request, 'admin/codes/generer_codes.html', context)
    
    def activer_codes(self, request, queryset):
        updated = queryset.update(status='actif')
        self.message_user(request, f"{updated} codes activés avec succès.")
    activer_codes.short_description = "Activer les codes sélectionnés"
    
    def desactiver_codes(self, request, queryset):
        updated = queryset.update(status='inactif')
        self.message_user(request, f"{updated} codes désactivés avec succès.")
    desactiver_codes.short_description = "Désactiver les codes sélectionnés"
    
    def generer_8000_codes(self, request, queryset):
        """Action pour générer 8000 codes automatiquement"""
        try:
            codes_generes = CodeAcces.generer_codes_pour_election(8000, 10)
            self.message_user(request, f"{len(codes_generes)} codes générés avec succès !")
        except Exception as e:
            self.message_user(request, f"Erreur: {str(e)}", level=messages.ERROR)
    generer_8000_codes.short_description = "Générer 8000 codes pour élection"