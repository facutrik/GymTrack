"""Hora de las clases, leída de la descripción de la actividad.

Ejemplos: "Lunes, Miércoles y Viernes 18:00 hs" o "Lun 9-11hs, Mié 11-13hs, Vie 16-18hs".
"""
import re
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from actividades.models import PATRON_PROFESOR

PATRON_TURNO = re.compile(r'(\d{1,2})(?::(\d{2}))?(?:\s*(?:-|a)\s*\d{1,2}(?::\d{2})?)?\s*hs', re.IGNORECASE)
PATRON_DIA = re.compile(r'\b(lun|mar|mi[eé]|jue|vie|s[aá]b|dom)\w*', re.IGNORECASE)
NUMERO_DIA = {'lu': 0, 'ma': 1, 'mi': 2, 'ju': 3, 'vi': 4, 'sa': 5, 'sá': 5, 'do': 6}


def _dias(texto):
    encontrados = list(PATRON_DIA.finditer(texto))
    numeros = [NUMERO_DIA[m.group(1)[:2].lower()] for m in encontrados]
    # "Lun a Vie" incluye los días del medio
    if len(numeros) == 2 and texto[encontrados[0].end():encontrados[1].start()].strip().lower() == 'a':
        return set(range(numeros[0], numeros[1] + 1))
    return set(numeros)


def turnos(actividad):
    """Lista de (día de la semana, hora, minutos) en que empieza la clase."""
    texto = PATRON_PROFESOR.sub('', actividad.descripcion or '')
    resultado, desde = [], 0
    for hallado in PATRON_TURNO.finditer(texto):
        hora, minutos = int(hallado.group(1)), int(hallado.group(2) or 0)
        if hora < 24 and minutos < 60:
            resultado.extend((dia, hora, minutos) for dia in _dias(texto[desde:hallado.start()]))
        desde = hallado.end()
    return resultado


def clase_por_empezar(actividad, ahora=None):
    """Hora de inicio de la clase de hoy si ya es tarde para cancelarla; None si todavía se puede."""
    ahora = timezone.localtime(ahora)
    anticipacion = timedelta(hours=settings.HORAS_ANTICIPACION_CANCELAR)
    for dia, hora, minutos in turnos(actividad):
        if dia != ahora.weekday():
            continue
        inicio = ahora.replace(hour=hora, minute=minutos, second=0, microsecond=0)
        if timedelta(0) <= inicio - ahora < anticipacion:
            return inicio
    return None
