from django.db import migrations


def create_technologies(apps, schema_editor):
    """Les technologies déjà saisies en texte deviennent des étiquettes."""
    Project = apps.get_model('professional_portfolio_app', 'Project')
    Technology = apps.get_model('professional_portfolio_app', 'Technology')
    for project in Project.objects.all():
        for name in dict.fromkeys(part.strip()[:60].strip() for part in project.techs.split(',')):
            if name:
                project.technologies.add(Technology.objects.filter(name__iexact=name).first() or Technology.objects.create(name=name))


class Migration(migrations.Migration):

    dependencies = [
        ('professional_portfolio_app', '0024_project_page'),
    ]

    operations = [
        migrations.RunPython(create_technologies, migrations.RunPython.noop),
    ]
