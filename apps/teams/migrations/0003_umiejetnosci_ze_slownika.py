"""Umiejętności startowe ze słownika branży (data/branze.json, BRANZA z env), żeby nowa instalacja nie startowała
z pustą listą. Tylko dopisuje brakujące (get_or_create) — potem koordynator zmienia je w panelu (Więcej → Umiejętności).
Cofnięcie migracji niczego nie usuwa: umiejętności mogą być już przypięte do osób i wydarzeń."""
from django.db import migrations


def dodaj(apps, schema_editor):
    from config.branza import biezaca
    Skill = apps.get_model('teams', 'Skill')
    for nazwa in biezaca()['umiejetnosci']:
        Skill.objects.get_or_create(name=nazwa[:60])


class Migration(migrations.Migration):
    dependencies = [('teams', '0002_historia_zmian')]
    operations = [migrations.RunPython(dodaj, migrations.RunPython.noop)]
