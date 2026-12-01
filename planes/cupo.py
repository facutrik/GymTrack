"""Límite de socios activos de cada plan."""
from planes.reglas import datos_plan, limite_socios
from usuarios.models import Usuario


def socios_activos():
    return Usuario.objects.filter(rol='socio', is_active=True, is_superuser=False).count()


def hay_lugar(request):
    limite = limite_socios(request)
    return limite is None or socios_activos() < limite


def mensaje_cupo(request):
    return f'Llegaste al límite de {limite_socios(request)} socios activos del plan {datos_plan(request)["nombre"]}.'
