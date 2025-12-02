# Votes/management/commands/initialiser_scores.py
from django.core.management.base import BaseCommand
from Votes.models import Candidat

class Command(BaseCommand):
    help = 'Initialise les scores pour tous les candidats existants'
    
    def handle(self, *args, **options):
        candidats = Candidat.objects.all()
        total = candidats.count()
        
        self.stdout.write(f'Initialisation des scores pour {total} candidats...')
        
        for index, candidat in enumerate(candidats, 1):
            ancien_score = candidat.score
            nouveau_score = candidat.maj_score()
            
            if ancien_score != nouveau_score:
                self.stdout.write(
                    f'{index}/{total}: {candidat} - Score: {ancien_score} → {nouveau_score}'
                )
            else:
                self.stdout.write(f'{index}/{total}: {candidat} - Score déjà correct: {ancien_score}')
        
        self.stdout.write(self.style.SUCCESS(f'Initialisation terminée pour {total} candidats.'))