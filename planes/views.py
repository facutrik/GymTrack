from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from planes.reglas import COOKIE, PLANES


@login_required
@require_POST
def elegir_plan(request):
    """Cambia el plan que se muestra (solo en el modo demostración y solo en este navegador)."""
    respuesta = redirect('dashboard')
    plan = request.POST.get('plan')
    if settings.DEMO_PLANES and plan in PLANES:
        respuesta.set_cookie(COOKIE, plan, max_age=30 * 24 * 3600, httponly=True, samesite='Lax',
                             secure=request.is_secure())
    return respuesta
