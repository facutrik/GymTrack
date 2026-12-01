"""Qué incluye cada plan de GymTrack y cuál está activo."""
from django.conf import settings

FUNCIONES = ('portal_socio', 'reservas', 'fichaje', 'novedades', 'rutinas')
PLANES = {
    'start': {'nombre': 'Start', 'limite': 200, 'funciones': frozenset()},
    'pro': {'nombre': 'Pro', 'limite': 600,
            'funciones': frozenset({'portal_socio', 'reservas', 'fichaje', 'novedades'})},
    'premium': {'nombre': 'Premium', 'limite': None, 'funciones': frozenset(FUNCIONES)},
}
PLAN_POR_DEFECTO = 'premium'
COOKIE = 'gymtrack_plan'   # plan elegido en el modo demostración (por navegador)


def plan_actual(request):
    """Clave del plan activo: el elegido en la demostración o el configurado en GYMTRACK_PLAN."""
    if settings.DEMO_PLANES:
        elegido = request.COOKIES.get(COOKIE)
        if elegido in PLANES:
            return elegido
    configurado = str(settings.PLAN).strip().lower()
    return configurado if configurado in PLANES else PLAN_POR_DEFECTO


def datos_plan(request):
    return PLANES[plan_actual(request)]


def incluye(request, funcion):
    return funcion in datos_plan(request)['funciones']


def limite_socios(request):
    return datos_plan(request)['limite']
