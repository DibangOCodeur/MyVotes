# Codes/utils.py
import secrets
import string
from .models import CodeAcces

def generer_codes_uniques(quantite=100, longueur=10):
    """
    Génère des codes uniques aléatoires
    """
    alphabet = string.ascii_uppercase + string.digits
    codes_generes = 0
    codes_existants = set(CodeAcces.objects.values_list('code', flat=True))
    
    nouveaux_codes = []
    while codes_generes < quantite:
        # Générer un code aléatoire
        code = ''.join(secrets.choice(alphabet) for _ in range(longueur))
        
        # Vérifier l'unicité
        if code not in codes_existants:
            nouveaux_codes.append(CodeAcces(code=code, status='inactif'))
            codes_existants.add(code)
            codes_generes += 1
    
    # Créer en batch pour plus d'efficacité
    CodeAcces.objects.bulk_create(nouveaux_codes)
    return codes_generes