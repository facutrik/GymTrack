"""Gestión de rutinas por el personal: la misma lógica para el panel de admin y el de recepción."""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse

from planes.middleware import avisar_no_incluido
from planes.reglas import incluye
from rutinas.models import DiaEntrenamiento, Ejercicio, Rutina
from usuarios.models import Usuario

RUTINAS_BASE = ['Adaptación', 'Hipertrofia', 'Fuerza']
DIAS_POR_RUTINA = 6
MAX_SERIES = 8   # las pantallas del socio muestran hasta 8 series


def _entero(valor, por_defecto, minimo, maximo):
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return por_defecto
    return min(max(numero, minimo), maximo)


def _volver(rutina, numero=None):
    """Vuelve al panel con la ventana de rutinas abierta en la misma rutina y día."""
    es_base = rutina.nombre in RUTINAS_BASE
    destino = 'basica' if es_base else 'socio'
    ident = rutina.id if es_base else rutina.socio_id
    extra = f'&dia={numero}' if numero else ''
    return redirect(f"{reverse('dashboard')}?rutina={destino}&id={ident}{extra}")


def _agregar(request):
    nombre = request.POST.get('nombre_ejercicio', '').strip()[:120]
    if not nombre:
        messages.error(request, 'Elegí un ejercicio del catálogo o escribí su nombre.')
        return redirect('dashboard')

    if request.POST.get('destino') == 'basica':
        rutina = get_object_or_404(Rutina, id=_entero(request.POST.get('rutina_basica_id'), 0, 0, 10**9),
                                   nombre__in=RUTINAS_BASE, tipo='gimnasio')
    else:
        socio = get_object_or_404(Usuario, id=_entero(request.POST.get('socio_usuario_id'), 0, 0, 10**9), rol='socio')
        rutina = (Rutina.objects.filter(socio=socio, tipo='gimnasio').exclude(nombre__in=RUTINAS_BASE).first()
                  or Rutina.objects.create(socio=socio, tipo='gimnasio',
                                           nombre=f'Plan Personalizado - {socio.first_name or socio.username}'[:100]))

    numero = _entero(request.POST.get('dia'), 1, 1, DIAS_POR_RUTINA)
    titulo = request.POST.get('titulo_dia', '').strip()
    nombre_dia = (f'Día {numero} - {titulo}' if titulo else f'Día {numero}')[:50]
    dia = next((d for d in rutina.dias.all() if d.numero == numero), None)
    if not dia:
        dia = DiaEntrenamiento.objects.create(rutina=rutina, numero_dia=numero, nombre_dia=nombre_dia, enfoque=titulo[:100])
    elif titulo and titulo != dia.titulo:
        dia.numero_dia, dia.nombre_dia, dia.enfoque = numero, nombre_dia, titulo[:100]
        dia.save()

    reps = request.POST.get('repeticiones', '').strip() or '10'
    peso = request.POST.get('peso', '').strip().replace(',', '.')
    if peso and peso != '0':
        reps = f'{reps} ({peso} kg)'
    Ejercicio.objects.create(
        dia=dia,
        nombre=nombre,
        series=_entero(request.POST.get('series'), 3, 1, MAX_SERIES),
        repeticiones=reps[:50],
        descanso=(request.POST.get('descanso', '').strip() or '90s')[:50],
    )
    messages.success(request, f"'{nombre}' agregado a {rutina.nombre} · {dia.nombre_dia}.")
    return _volver(rutina, numero)


def _editar(request):
    ejercicio = get_object_or_404(Ejercicio, id=_entero(request.POST.get('ejercicio_id'), 0, 0, 10**9))
    ejercicio.nombre = request.POST.get('nombre_ejercicio', '').strip()[:120] or ejercicio.nombre
    ejercicio.series = _entero(request.POST.get('series'), ejercicio.series, 1, MAX_SERIES)
    ejercicio.repeticiones = request.POST.get('repeticiones', '').strip()[:50] or ejercicio.repeticiones
    ejercicio.descanso = request.POST.get('descanso', '').strip()[:50] or ejercicio.descanso
    ejercicio.save()
    messages.success(request, f"Ejercicio '{ejercicio.nombre}' actualizado.")
    return _volver(ejercicio.dia.rutina, ejercicio.dia.numero)


def _eliminar(request):
    ejercicio = get_object_or_404(Ejercicio, id=_entero(request.POST.get('ejercicio_id'), 0, 0, 10**9))
    dia, rutina, numero = ejercicio.dia, ejercicio.dia.rutina, ejercicio.dia.numero
    ejercicio.delete()
    if not dia.ejercicios.exists() and rutina.nombre not in RUTINAS_BASE:
        dia.delete()   # un día vacío no se le muestra al socio
    messages.success(request, 'Ejercicio eliminado de la rutina.')
    return _volver(rutina, numero)


ACCIONES = {'agregar': _agregar, 'editar': _editar, 'eliminar': _eliminar}


def procesar_rutinas(request, prefijo):
    """Si el POST es una acción de rutinas la ejecuta y devuelve la respuesta; si no, None."""
    if request.method != 'POST':
        return None
    for nombre, funcion in ACCIONES.items():
        if request.POST.get('accion') == f'{prefijo}_{nombre}_ejercicio_rutina':
            if not incluye(request, 'rutinas'):
                avisar_no_incluido(request)
                return redirect('dashboard')
            return funcion(request)
    return None


def contexto_rutinas():
    return {
        'rutinas_basicas': Rutina.objects.filter(nombre__in=RUTINAS_BASE, tipo='gimnasio')
                                         .prefetch_related('dias__ejercicios').order_by('id'),
        'rutinas_socios': Rutina.objects.filter(tipo='gimnasio').exclude(nombre__in=RUTINAS_BASE)
                                        .select_related('socio').prefetch_related('dias__ejercicios'),
        'socios_rutina': Usuario.objects.filter(rol='socio', is_active=True, is_superuser=False).order_by('first_name', 'last_name'),
        'dias_rutina': range(1, DIAS_POR_RUTINA + 1),
    }
