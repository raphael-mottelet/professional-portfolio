from django.db import migrations


def forget_cutouts(apps, schema_editor):
    """Le formulaire ne propose plus de découpes : celles déjà envoyées ne doivent plus modifier les photos. Leurs fichiers restent sur le disque."""
    apps.get_model('professional_portfolio_app', 'PresentationPhoto').objects.update(cutout_middle='', cutout_front='')


class Migration(migrations.Migration):

    dependencies = [
        ('professional_portfolio_app', '0026_watermark'),
    ]

    operations = [
        migrations.RunPython(forget_cutouts, migrations.RunPython.noop),
    ]
