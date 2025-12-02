# Votes/models.py
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models import F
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
        ('second_tour', 'Second tour requis'),
    ]
    
    nom = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    date_debut = models.DateTimeField()
    date_fin = models.DateTimeField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='preparation')
    date_creation = models.DateTimeField(auto_now_add=True)
    # Champ pour stocker si l'élection est en second tour
    en_second_tour = models.BooleanField(default=False)
    # Champ pour stocker les candidats qualifiés pour le second tour
    candidats_second_tour = models.ManyToManyField('Candidat', related_name='elections_second_tour', blank=True)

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
    
    def get_total_scores(self):
        """Retourne la somme de tous les scores des candidats"""
        return sum(candidat.score for candidat in self.candidats.all())
    
    def get_resultats(self):
        """Retourne les résultats détaillés par candidat basés sur les scores"""
        resultats = []
        total_scores = self.get_total_scores()
        
        for candidat in self.candidats.all():
            score_candidat = candidat.score
            pourcentage = (score_candidat / total_scores * 100) if total_scores > 0 else 0
            
            resultats.append({
                'candidat': candidat,
                'score': score_candidat,
                'pourcentage': round(pourcentage, 2)
            })
        
        # Trier par score décroissant
        resultats.sort(key=lambda x: x['score'], reverse=True)
        return resultats
    
    def get_taux_participation(self):
        """Calcule le taux de participation"""
        total_votes = self.get_total_votes()
        total_electeurs = Electeur.objects.filter(statut='inscrit').count()
        if total_electeurs > 0:
            return round((total_votes / total_electeurs) * 100, 2)
        return 0
    
    def get_candidats_en_tete(self):
        """Retourne les candidats en tête (peut être un seul ou plusieurs en cas d'égalité)"""
        resultats = self.get_resultats()
        if not resultats:
            return []
        
        meilleur_score = resultats[0]['score']
        candidats_en_tete = [r['candidat'] for r in resultats if r['score'] == meilleur_score]
        
        return candidats_en_tete
    
    def verifier_second_tour(self):
        """Vérifie si un second tour est nécessaire"""
        resultats = self.get_resultats()
        
        if len(resultats) < 2:
            return False
        
        # Si un candidat a plus de 50% des scores, pas de second tour
        total_scores = self.get_total_scores()
        if total_scores == 0:
            return False
        
        premier_score = resultats[0]['score']
        pourcentage_premier = (premier_score / total_scores * 100)
        
        # Si le premier a plus de 50%, pas de second tour
        if pourcentage_premier > 50:
            return False
        
        # Vérifier si plusieurs candidats sont à égalité pour la première place
        candidats_en_tete = self.get_candidats_en_tete()
        
        if len(candidats_en_tete) > 1:
            # Égalité pour la première place -> second tour
            return True
        
        # Si le premier n'a pas plus de 50% et qu'il n'y a pas d'égalité,
        # vérifier s'il y a un second tour nécessaire selon les règles
        # (par exemple, prendre les 2 premiers)
        if len(resultats) >= 2:
            # Marquer cette élection comme nécessitant un second tour
            self.status = 'second_tour'
            self.en_second_tour = True
            
            # Ajouter les 2 premiers candidats au second tour
            candidats_qualifies = [resultats[0]['candidat'], resultats[1]['candidat']]
            self.candidats_second_tour.set(candidats_qualifies)
            
            self.save()
            return True
        
        return False
    
    def preparer_second_tour(self):
        """Prépare l'élection pour un second tour"""
        if not self.en_second_tour:
            return False
        
        # Réinitialiser les scores pour le second tour
        for candidat in self.candidats_second_tour.all():
            candidat.reinitialiser_score()
        
        # Réinitialiser les votes
        Vote.objects.filter(election=self).delete()
        
        # Réinitialiser le statut des électeurs
        Electeur.objects.filter(votes__election=self).update(statut='inscrit', date_vote=None)
        
        # Mettre à jour les dates pour le second tour
        self.date_debut = timezone.now()
        self.date_fin = timezone.now() + timezone.timedelta(days=7)  # Par exemple, 7 jours pour le second tour
        self.status = 'active'
        self.save()
        
        return True
    
    def get_candidat_gagnant(self):
        """Retourne le candidat gagnant (après second tour si nécessaire)"""
        if self.en_second_tour and self.status == 'terminee':
            # Pour le second tour, le gagnant est celui avec le plus haut score
            resultats = self.get_resultats()
            return resultats[0]['candidat'] if resultats else None
        
        # Pour le premier tour ou élection sans second tour
        resultats = self.get_resultats()
        if not resultats:
            return None
        
        premier_score = resultats[0]['score']
        total_scores = self.get_total_scores()
        
        if total_scores == 0:
            return None
        
        pourcentage_premier = (premier_score / total_scores * 100)
        
        # Si le premier a plus de 50%, c'est le gagnant
        if pourcentage_premier > 50:
            return resultats[0]['candidat']
        
        # Sinon, pas de gagnant direct (second tour nécessaire)
        return None
    
    def get_nombre_candidats(self):
        """Retourne le nombre de candidats"""
        return self.candidats.count()
    
    def cloturer_election(self):
        """Clôture l'élection et vérifie si un second tour est nécessaire"""
        self.status = 'terminee'
        self.save()
        
        # Vérifier si un second tour est nécessaire
        if self.verifier_second_tour():
            # Préparer le second tour
            self.preparer_second_tour()
            return 'second_tour_requis'
        
        return 'terminee'




def candidat_photo_path(instance, filename):
    nom_slug = slugify(instance.nom)
    
    if not nom_slug:
        nom_slug = 'candidat'
    
    ext = filename.split('.')[-1]
    
    if instance.pk:
        new_filename = f'{instance.pk}.{ext}'
    else:
        import time
        new_filename = f'{int(time.time())}.{ext}'
    return f'candidats/{nom_slug}/{new_filename}'

class Candidat(models.Model):
    election = models.ForeignKey(Election, on_delete=models.CASCADE, related_name='candidats')
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    slogant = models.CharField(max_length=150, blank=True)
    description = models.TextField(blank=True)
    photo = models.ImageField(upload_to=candidat_photo_path, null=True, blank=True)
    ordre_affichage = models.PositiveIntegerField(default=0)
    
    # Champ score - mis à jour à chaque vote
    score = models.PositiveIntegerField(default=0, verbose_name="Score")
    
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
    
    def get_score(self):
        """Retourne le score actuel du candidat"""
        return self.score
    
    def get_pourcentage(self):
        """Retourne le pourcentage de scores pour ce candidat"""
        total_scores_election = self.election.get_total_scores()
        if total_scores_election > 0:
            return round((self.score / total_scores_election) * 100, 2)
        return 0
    
    def get_suffrages(self):
        """Retourne le nombre de suffrages exprimés pour ce candidat"""
        return self.get_nb_votes()
    
    def get_position(self):
        """Retourne la position du candidat dans le classement basé sur le score"""
        resultats = self.election.get_resultats()
        for index, resultat in enumerate(resultats, 1):
            if resultat['candidat'] == self:
                return index
        return None
    
    def incrementer_score(self, increment=1):
        """Incrémente le score du candidat de manière atomique"""
        # Utiliser F() pour éviter les problèmes de concurrence
        Candidat.objects.filter(id=self.id).update(score=F('score') + increment)
        # Recharger l'instance depuis la base de données
        self.refresh_from_db()
        return self.score
    
    def reinitialiser_score(self):
        """Réinitialise le score à 0"""
        self.score = 0
        self.save(update_fields=['score'])
        return self.score
    
    def est_qualifie_second_tour(self):
        """Vérifie si le candidat est qualifié pour le second tour"""
        return self in self.election.candidats_second_tour.all()
    
    def save(self, *args, **kwargs):
        """S'assurer que le score est toujours synchronisé"""
        # Ne pas mettre à jour automatiquement le score ici
        # Le score sera mis à jour via incrementer_score()
        super().save(*args, **kwargs)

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
        
        # Incrémenter le score du candidat lorsqu'un vote est enregistré
        if not self.pk:  # Seulement pour les nouveaux votes
            self.candidat.incrementer_score()
        
        super().save(*args, **kwargs)
    
    def delete(self, *args, **kwargs):
        """Lorsqu'un vote est supprimé, décrémenter le score"""
        # Stocker l'ID du candidat avant suppression
        candidat_id = self.candidat_id
        election_id = self.election_id
        
        # Supprimer le vote
        super().delete(*args, **kwargs)
        
        # Décrémenter le score du candidat
        try:
            candidat = Candidat.objects.get(id=candidat_id, election_id=election_id)
            if candidat.score > 0:
                candidat.score -= 1
                candidat.save(update_fields=['score'])
        except Candidat.DoesNotExist:
            pass