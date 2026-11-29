"""Inicio de sesión con bloqueo temporal tras varios intentos fallidos."""
import hashlib
import math
import time

from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm
from django.core.cache import cache
from django.core.exceptions import ValidationError


class LoginConBloqueo(AuthenticationForm):
    mensaje_bloqueo = ''

    def _bloquear(self, hasta):
        segundos = max(math.ceil(hasta - time.time()), 1)
        self.mensaje_bloqueo = (f'Demasiados intentos fallidos. Esperá {segundos} segundo{"s" if segundos != 1 else ""} '
                                'y volvé a intentar.')
        raise ValidationError(self.mensaje_bloqueo, code='bloqueado')

    def clean(self):
        usuario = (self.cleaned_data.get('username') or '').lower()
        clave = 'login:' + hashlib.sha256(usuario.encode()).hexdigest()
        hasta = cache.get(clave + ':bloqueo')
        if hasta:
            self._bloquear(hasta)   # mientras dura el bloqueo ni siquiera se revisa la contraseña
        try:
            datos = super().clean()
        except ValidationError:
            intentos = cache.get(clave, 0) + 1
            if intentos >= settings.LOGIN_MAX_INTENTOS:
                hasta = time.time() + settings.LOGIN_SEGUNDOS_BLOQUEO
                cache.set(clave + ':bloqueo', hasta, settings.LOGIN_SEGUNDOS_BLOQUEO)
                cache.delete(clave)
                self._bloquear(hasta)
            cache.set(clave, intentos, 15 * 60)
            raise
        cache.delete(clave)
        return datos
