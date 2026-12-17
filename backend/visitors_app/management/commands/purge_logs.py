from django.core.management.base import BaseCommand

from visitors_app.logs import purge_logs


class Command(BaseCommand):
    help = 'Efface les journaux plus anciens que LOG_RETENTION_DAYS. Se fait aussi tout seul, une fois par jour.'

    def handle(self, *args, **options):
        for name, count in purge_logs().items():
            self.stdout.write(f'{name} : {count} ligne(s) effacée(s)')
