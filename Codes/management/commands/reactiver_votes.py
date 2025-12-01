from django.core.management.base import BaseCommand
from django.core.cache import cache

class Command(BaseCommand):
    help = 'Réactive les votes'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Confirmer la réactivation des votes',
        )
    
    def handle(self, *args, **options):
        if not options['confirm']:
            self.stdout.write(
                self.style.WARNING(
                    '⚠️  Cette commande réactivera les votes. '
                    'Utilisez --confirm pour exécuter.'
                )
            )
            return
        
        cache.delete('votes_coupes')
        self.stdout.write(
            self.style.SUCCESS('✅ Votes réactivés avec succès !')
        )