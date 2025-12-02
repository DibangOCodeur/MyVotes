# ===== SIGNALS POUR MISE À JOUR AUTOMATIQUE DES SCORES =====
from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver

@receiver(post_save, sender=Vote)
def maj_score_apres_vote(sender, instance, created, **kwargs):
    """
    Met à jour le score du candidat après chaque vote créé
    """
    if created:
        try:
            candidat = instance.candidat
            # Incrémente le score
            candidat.score += 1
            candidat.save(update_fields=['score'])
        except Exception as e:
            # Log l'erreur mais ne bloque pas le processus
            print(f"Erreur lors de la mise à jour du score: {e}")

@receiver(post_delete, sender=Vote)
def maj_score_apres_suppression_vote(sender, instance, **kwargs):
    """
    Met à jour le score du candidat après suppression d'un vote
    """
    try:
        candidat = instance.candidat
        # Décrémente le score (mais pas en dessous de 0)
        candidat.score = max(0, candidat.score - 1)
        candidat.save(update_fields=['score'])
    except Exception as e:
        print(f"Erreur lors de la mise à jour du score après suppression: {e}")

@receiver(post_save, sender=Candidat)
def initialiser_score_candidat(sender, instance, created, **kwargs):
    """
    Initialise le score pour un nouveau candidat
    """
    if created:
        try:
            # Initialiser le score avec les votes existants
            instance.maj_score()
        except Exception as e:
            print(f"Erreur lors de l'initialisation du score: {e}")

@receiver(pre_save, sender=Election)
def reinitialiser_scores_si_annulee(sender, instance, **kwargs):
    """
    Réinitialise les scores si l'élection est annulée
    """
    if instance.pk:
        ancien_election = Election.objects.get(pk=instance.pk)
        if ancien_election.status != 'annulee' and instance.status == 'annulee':
            # Si l'élection vient d'être annulée, réinitialiser les scores
            for candidat in instance.candidats.all():
                candidat.reinitialiser_score()