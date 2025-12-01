from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import secrets
import string

class CodeAccesManager(models.Manager):
    def generer_codes_automatiques(self, quantite=100, longueur=10, statut_initial='inactif'):
        """Génère automatiquement des codes uniques"""
        alphabet = string.ascii_uppercase + string.digits
        codes_generes = 0
        codes_existants = set(CodeAcces.objects.values_list('code', flat=True))
        
        nouveaux_codes = []
        while codes_generes < quantite:
            code = ''.join(secrets.choice(alphabet) for _ in range(longueur))
            
            if code not in codes_existants:
                nouveaux_codes.append(CodeAcces(
                    code=code, 
                    status=statut_initial,
                ))
                codes_existants.add(code)
                codes_generes += 1
        
        codes_crees = CodeAcces.objects.bulk_create(nouveaux_codes)
        return codes_crees

class CodeAcces(models.Model):
    STATUS_CHOICES = [
        ('inactif', 'Inactif'),
        ('actif', 'Actif'),
        ('utilise', 'Utilisé'),
        ('bloque', 'Bloqué'),
    ]
    
    code = models.CharField(max_length=20, unique=True, db_index=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='inactif')
    date_creation = models.DateTimeField(auto_now_add=True)
    date_utilisation = models.DateTimeField(null=True, blank=True)
    date_expiration = models.DateTimeField(null=True, blank=True)
    utilise_par = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='codes_acces'
    )
    ip_utilisation = models.GenericIPAddressField(null=True, blank=True)
    
    objects = CodeAccesManager()
    
    class Meta:
        verbose_name = "Code d'accès"
        verbose_name_plural = "Codes d'accès"
        ordering = ['-date_creation']
    
    def __str__(self):
        return f"{self.code} ({self.status})"
    
    def utiliser(self, user, ip_address):
        """Marquer le code comme utilisé"""
        if self.status == 'utilise':
            return False
        
        self.status = 'utilise'
        self.utilise_par = user
        self.ip_utilisation = ip_address
        self.date_utilisation = timezone.now()
        self.save()
        return True
    
    def est_valide(self):
        """Vérifier si le code est valide"""
        if self.status != 'actif':
            return False
        if self.date_expiration and timezone.now() > self.date_expiration:
            self.status = 'inactif'
            self.save()
            return False
        return True
    
    @classmethod
    def generer_codes_pour_election(cls, quantite=8000, longueur=10):
        """Méthode de classe pour générer les 8000 codes automatiquement"""
        return cls.objects.generer_codes_automatiques(quantite, longueur, 'actif')

    @classmethod
    def expirer_codes_automatiquement(cls):
        """Expire automatiquement les codes basé sur la date d'expiration"""
        codes_expires = cls.objects.filter(
            date_expiration__lte=timezone.now(),
            status__in=['actif', 'inactif']
        ).update(status='inactif')
        
        return codes_expires


    @classmethod
    def couper_tous_les_votes(cls):
        """
        Coupe les votes sans désactiver les codes
        Les codes restent actifs mais les électeurs ne peuvent plus voter
        Cette méthode change le statut du système, pas des codes individuels
        """
        # Ici on ne change pas le statut des codes
        # On pourrait ajouter un champ global pour contrôler l'état du système
        from django.core.cache import cache
        cache.set('votes_coupes', True, timeout=None)
        
        # Retourner le nombre de codes actifs (pour information)
        return cls.objects.filter(status='actif').count()
    
    @classmethod
    def votes_sont_coupes(cls):
        """Vérifie si les votes sont coupés"""
        from django.core.cache import cache
        return cache.get('votes_coupes', False)