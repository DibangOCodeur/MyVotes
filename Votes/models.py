# Votes/models.py
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import uuid

class Electeur(models.Model):
    STATUT_CHOICES = [
        ('inscrit', 'Inscrit'),
        ('a_vote', 'A voté'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='electeur')
    code_acces = models.OneToOneField('Codes.CodeAcces', on_delete=models.CASCADE, related_name='electeur')
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='inscrit')
    date_inscription = models.DateTimeField(auto_now_add=True)
    date_vote = models.DateTimeField(null=True, blank=True)
    ip_inscription = models.GenericIPAddressField(null=True, blank=True)
    
    class Meta:
        verbose_name = "Électeur"
        verbose_name_plural = "Électeurs"
        ordering = ['-date_inscription']
    
    def __str__(self):
        return f"Électeur {self.user.username}"
    
    def peut_voter(self, election):
        """Vérifie si l'électeur peut voter pour une élection spécifique"""
        return (self.statut == 'inscrit' and 
                self.code_acces.est_valide() and 
                not self.a_deja_vote(election))
    
    def a_deja_vote(self, election):
        """Vérifie si l'électeur a déjà voté pour une élection spécifique"""
        return Vote.objects.filter(election=election, electeur=self).exists()
    
    def marquer_comme_a_vote(self):
        """Marque l'électeur comme ayant voté"""
        self.statut = 'a_vote'
        self.date_vote = timezone.now()
        self.save()

class Election(models.Model):
    STATUS_CHOICES = [
        ('preparation', 'En préparation'),
        ('active', 'Active'),
        ('terminee', 'Terminée'),
        ('annulee', 'Annulée'),
    ]
    
    nom = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    date_debut = models.DateTimeField()
    date_fin = models.DateTimeField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='preparation')
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Élection"
        verbose_name_plural = "Élections"
        ordering = ['-date_debut']
    
    def __str__(self):
        return self.nom
    
    def est_en_cours(self):
        now = timezone.now()
        return self.date_debut <= now <= self.date_fin and self.status == 'active'
    
    def get_total_votes(self):
        """Retourne le nombre total de votes pour cette élection"""
        return self.votes.count()
    
    def get_resultats(self):
        """Retourne les résultats détaillés par candidat"""
        resultats = []
        total_votes = self.get_total_votes()
        
        for candidat in self.candidats.all():
            votes_candidat = candidat.get_nb_votes()
            pourcentage = (votes_candidat / total_votes * 100) if total_votes > 0 else 0
            
            resultats.append({
                'candidat': candidat,
                'nb_votes': votes_candidat,
                'pourcentage': round(pourcentage, 2)
            })
        
        # Trier par nombre de votes décroissant
        resultats.sort(key=lambda x: x['nb_votes'], reverse=True)
        return resultats
    
    def get_taux_participation(self):
        """Calcule le taux de participation"""
        total_votes = self.get_total_votes()
        total_electeurs = Electeur.objects.count()
        if total_electeurs > 0:
            return round((total_votes / total_electeurs) * 100, 2)
        return 0
    
    def get_candidat_gagnant(self):
        """Retourne le candidat gagnant"""
        resultats = self.get_resultats()
        return resultats[0]['candidat'] if resultats else None
    
    def get_nombre_candidats(self):
        """Retourne le nombre de candidats"""
        return self.candidats.count()

class Candidat(models.Model):
    election = models.ForeignKey(Election, on_delete=models.CASCADE, related_name='candidats')
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    slogant = models.CharField(max_length=150, blank=True)
    description = models.TextField(blank=True)
    photo = models.ImageField(upload_to='candidats/', null=True, blank=True)
    ordre_affichage = models.PositiveIntegerField(default=0)
    
    class Meta:
        verbose_name = "Candidat"
        verbose_name_plural = "Candidats"
        ordering = ['ordre_affichage', 'nom']
    
    def __str__(self):
        return f"{self.prenom} {self.nom}"
    
    def nom_complet(self):
        return f"{self.prenom} {self.nom}"

    def get_nb_votes(self):
        """Retourne le nombre de votes pour ce candidat"""
        return self.votes.count()
    
    def get_pourcentage(self):
        """Retourne le pourcentage de votes pour ce candidat"""
        total_votes_election = self.election.get_total_votes()
        if total_votes_election > 0:
            return round((self.get_nb_votes() / total_votes_election) * 100, 2)
        return 0
    
    def get_suffrages(self):
        """Retourne le nombre de suffrages exprimés pour ce candidat"""
        return self.get_nb_votes()
    
    def get_position(self):
        """Retourne la position du candidat dans le classement"""
        resultats = self.election.get_resultats()
        for index, resultat in enumerate(resultats, 1):
            if resultat['candidat'] == self:
                return index
        return None

class Vote(models.Model):
    election = models.ForeignKey(Election, on_delete=models.CASCADE, related_name='votes')
    candidat = models.ForeignKey(Candidat, on_delete=models.CASCADE, related_name='votes')
    electeur = models.ForeignKey(Electeur, on_delete=models.CASCADE, related_name='votes')
    date_vote = models.DateTimeField(auto_now_add=True)
    ip_vote = models.GenericIPAddressField()
    anonyme_id = models.CharField(max_length=50, unique=True, editable=False)
    
    class Meta:
        verbose_name = "Vote"
        verbose_name_plural = "Votes"
        ordering = ['-date_vote']
        constraints = [
            models.UniqueConstraint(fields=['election', 'electeur'], name='vote_unique_par_election')
        ]
    
    def __str__(self):
        return f"Vote {self.anonyme_id} pour {self.candidat}"
    
    def save(self, *args, **kwargs):
        if not self.anonyme_id:
            self.anonyme_id = f"vote_{uuid.uuid4().hex[:10]}"
        super().save(*args, **kwargs)