from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from Codes.models import CodeAcces
from Votes.models import Electeur
import secrets
import string

class Command(BaseCommand):
    help = 'Corrige les utilisateurs sans profil électeur'

    def handle(self, *args, **options):
        # Trouver tous les utilisateurs non-staff sans profil électeur
        users_sans_electeur = User.objects.filter(
            is_staff=False,
            electeur__isnull=True
        )
        
        self.stdout.write(f"📋 {users_sans_electeur.count()} utilisateurs sans profil électeur trouvés")
        
        for user in users_sans_electeur:
            try:
                # Vérifier si l'utilisateur a un code d'accès associé
                code_acces = CodeAcces.objects.filter(utilise_par=user).first()
                
                if not code_acces:
                    # Créer un code d'accès pour cet utilisateur
                    alphabet = string.ascii_uppercase + string.digits
                    code = ''.join(secrets.choice(alphabet) for _ in range(10))
                    
                    # Vérifier l'unicité
                    while CodeAcces.objects.filter(code=code).exists():
                        code = ''.join(secrets.choice(alphabet) for _ in range(10))
                    
                    code_acces = CodeAcces.objects.create(
                        code=code,
                        status='utilise',
                        utilise_par=user
                    )
                
                # Créer le profil électeur
                Electeur.objects.create(
                    user=user,
                    code_acces=code_acces,
                    statut='a_vote'  # Supposer qu'ils ont déjà voté
                )
                
                self.stdout.write(
                    self.style.SUCCESS(f"✅ Profil électeur créé pour {user.username}")
                )
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f"❌ Erreur pour {user.username}: {str(e)}")
                )