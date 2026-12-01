from django.conf import settings

from planes.reglas import FUNCIONES, PLANES, plan_actual


def plan(request):
    """{{ plan.rutinas }}, {{ plan.nombre }}, etc. en todas las plantillas."""
    clave = plan_actual(request)
    datos = PLANES[clave]
    return {'plan': {
        'clave': clave,
        'nombre': datos['nombre'],
        'limite': datos['limite'],
        'demo': settings.DEMO_PLANES,
        'opciones': [(c, p['nombre']) for c, p in PLANES.items()],
        **{funcion: funcion in datos['funciones'] for funcion in FUNCIONES},
    }}
