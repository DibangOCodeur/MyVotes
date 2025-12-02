from django.apps import AppConfig

class VotesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'Votes'
    
    def ready(self):
        """Import des signaux lors du démarrage de l'application"""
        from . import models  # Cela activera les signaux