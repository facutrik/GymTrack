from django.db import migrations

ANTERIORES = ('Funcional + Cardio', 'Funcional+Cardio')


def renombrar(apps, schema_editor):
    """La disciplina "Funcional + Cardio" pasa a llamarse "Cardio" (en cada base donde se aplique)."""
    for modelo in ('Actividad', 'Clase'):
        objetos = apps.get_model('actividades', modelo).objects
        for anterior in ANTERIORES:
            objetos.filter(nombre__iexact=anterior).update(nombre='Cardio')


class Migration(migrations.Migration):

    dependencies = [
        ('actividades', '0003_remove_actividad_cupo_maximo_remove_clase_dia_semana_and_more'),
    ]

    operations = [
        migrations.RunPython(renombrar, migrations.RunPython.noop),
    ]
