from django.core.management.base import BaseCommand

from ai_agent_app.models import AgentContext
from professional_portfolio_app.models import Education, Experience, Presentation, Project, ProjectImage, Translation
from professional_portfolio_app.translation import memory


class Command(BaseCommand):
    help = 'Traduit le contenu de la base qui ne l\'est pas encore. Les traductions corrigées à la main sont gardées.'

    def handle(self, *args, **options):
        texts = [text for model in (Presentation, Experience, Education, Project, ProjectImage, AgentContext) for item in model.objects.all() for text in memory.get_texts(item)]
        # Les traductions automatiques de textes supprimés ne servent plus.
        Translation.objects.exclude(key__in=[memory.get_key(text) for text in texts]).exclude(status=Translation.MANUAL).delete()
        for translation in Translation.objects.filter(status=Translation.PENDING):
            memory.update(translation)
        memory.remember(texts)
        pending = Translation.objects.filter(status=Translation.PENDING).count()
        self.stdout.write(f'{Translation.objects.count()} textes en mémoire, {pending} en attente de traduction.')
        if pending:
            self.stdout.write('Modèles absents : python manage.py download_translation_models, ou traduire dans l\'administration.')
