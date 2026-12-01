"""Bloquea las direcciones de las funciones que el plan activo no incluye."""
from django.contrib import messages
from django.shortcuts import redirect, render

from planes.reglas import datos_plan, incluye

FUNCION_DE_URL = {
    'mis_reservas': 'reservas', 'reservas_empleado': 'reservas', 'admin_actividades': 'reservas',
    'mi_rutina': 'rutinas', 'guardar_ultima_rutina': 'rutinas',
    'novedades': 'novedades', 'novedades_leidas': 'novedades',
}
# Pantallas del socio: sin portal, en todas ve un aviso
URLS_PORTAL = {'dashboard', 'mi_rutina', 'mis_reservas', 'mis_pagos', 'mi_perfil', 'guardar_ultima_rutina',
               'ver_comprobante'}


def avisar_no_incluido(request):
    messages.warning(request, f'Esta función no está incluida en el plan {datos_plan(request)["nombre"]}.')


class PlanMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        user = request.user
        if not user.is_authenticated:
            return None   # cada pantalla ya pide iniciar sesión
        url = request.resolver_match.url_name
        es_socio = not user.is_superuser and user.rol == 'socio'
        if es_socio and url in URLS_PORTAL and not incluye(request, 'portal_socio'):
            return render(request, 'planes/sin_portal.html')
        funcion = FUNCION_DE_URL.get(url)
        if funcion and not incluye(request, funcion):
            avisar_no_incluido(request)
            return redirect('dashboard')
        return None
