"""Horario de atención: fuera de él no se registran ingresos de socios."""
from django.conf import settings
from django.utils import timezone


def fuera_de_horario(ahora=None):
    """Mensaje de rechazo si el gimnasio está cerrado en este momento; '' si se puede ingresar."""
    if not settings.CONTROL_HORARIO:
        return ''
    ahora = timezone.localtime(ahora)
    franja = settings.HORARIO_INGRESOS.get(ahora.weekday())   # 0 = lunes
    if franja and franja[0] <= ahora.hour < franja[1]:
        return ''
    return ('El establecimiento se encuentra fuera de horario de atención '
            f'({settings.DATOS_GIMNASIO["horario_atencion"]}).')
