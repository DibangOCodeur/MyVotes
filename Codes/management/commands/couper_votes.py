# Codes/management/commands/couper_votes.py
from django.core.management.base import BaseCommand
from Codes.models import CodeAcces

class Command(BaseCommand):
    help = 'Coupe tous les votes en désactivant les codes'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Confirmer la coupure des votes',
        )
    
    def handle(self, *args, **options):
        if not options['confirm']:
            self.stdout.write(
                self.style.WARNING(
                    '⚠️  Cette commande désactivera tous les codes. '
                    'Utilisez --confirm pour exécuter.'
                )
            )
            return
        
        count = CodeAcces.couper_tous_les_votes()
        self.stdout.write(
            self.style.SUCCESS(
                f'✅ {count} codes ont été désactivés. '
                'Les votes sont maintenant coupés.'
            )
        )