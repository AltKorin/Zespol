from django.contrib.postgres.operations import BtreeGistExtension
from django.db import migrations


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        # Wymagane przez ExclusionConstraint w Assignment (R4 — kolizje terminów).
        BtreeGistExtension(),
    ]
