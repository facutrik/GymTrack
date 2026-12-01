"""Pruebas de los planes Start, Pro y Premium (DB_ENGINE=sqlite python manage.py test planes)."""
from datetime import date
from unittest import mock

from django.conf import settings
from django.template.context import BaseContext
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from actividades.models import Actividad, Clase
from membresias.models import Plan
from novedades.models import Novedad
from pagos.models import Pago
from planes import reglas
from planes.middleware import FUNCION_DE_URL
from reservas.models import Reserva
from rutinas.models import Ejercicio, Rutina
from socios.models import Socio
from usuarios.models import AsistenciaEmpleado, Usuario


def _copiar_contexto(self):
    # Django 4.2 no puede copiar el contexto de las plantillas en Python 3.14 (solo afecta a las pruebas)
    copia = object.__new__(self.__class__)
    copia.__dict__.update(self.__dict__)
    copia.dicts = self.dicts[:]
    return copia


BaseContext.__copy__ = _copiar_contexto
CLAVE = 'Clave-de-prueba-123'


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend', PLAN='premium',
                   DEMO_PLANES=False, CONTROL_HORARIO=False)
class BasePlanes(TestCase):
    def setUp(self):
        def crear(nombre, rol, **extra):
            return Usuario.objects.create_user(username=nombre, password=CLAVE, first_name=rol, rol=rol, **extra)

        self.admin = crear('jefe', 'admin')
        self.recep = crear('mostrador', 'recepcion')
        self.socio = crear('30000001', 'socio')

    def entrar(self, usuario):
        self.client.force_login(usuario)
        return self.client

    def con_plan(self, plan):
        return override_settings(PLAN=plan)


class ReglasTests(BasePlanes):
    def peticion(self, cookie=None):
        peticion = RequestFactory().get('/')
        if cookie:
            peticion.COOKIES[reglas.COOKIE] = cookie
        return peticion

    def test_tabla_de_funciones(self):
        self.assertEqual([reglas.PLANES[p]['limite'] for p in ('start', 'pro', 'premium')], [200, 600, None])
        self.assertEqual(reglas.PLANES['start']['funciones'], frozenset())
        self.assertEqual(reglas.PLANES['pro']['funciones'], {'portal_socio', 'reservas', 'fichaje', 'novedades'})
        self.assertEqual(reglas.PLANES['premium']['funciones'], set(reglas.FUNCIONES))
        self.assertEqual(len(reglas.FUNCIONES), 5)

    def test_plan_invalido_es_premium(self):
        with override_settings(PLAN='xx', DEMO_PLANES=True):
            self.assertEqual(reglas.plan_actual(self.peticion('zz')), 'premium')

    def test_cookie_solo_cuenta_en_demo(self):
        with override_settings(PLAN='pro'):
            self.assertEqual(reglas.plan_actual(self.peticion('start')), 'pro')
            with override_settings(DEMO_PLANES=True):
                self.assertEqual(reglas.plan_actual(self.peticion('start')), 'start')

    @override_settings(DEMO_PLANES=True)
    def test_elegir_plan_persiste_tras_cerrar_sesion(self):
        c = self.entrar(self.admin)
        self.assertEqual(c.post('/plan/', {'plan': 'start'}).status_code, 302)
        c.post('/logout/')
        c.login(username='mostrador', password=CLAVE)
        self.assertEqual(c.get('/dashboard/').context['plan']['clave'], 'start')

    def test_elegir_plan_requiere_demo_post_y_sesion(self):
        self.assertEqual(self.client.post('/plan/', {'plan': 'start'}).status_code, 302)
        c = self.entrar(self.admin)
        self.assertNotIn(reglas.COOKIE, c.post('/plan/', {'plan': 'start'}).cookies)
        with override_settings(DEMO_PLANES=True):
            self.assertEqual(c.get('/plan/').status_code, 405)
            self.assertNotIn(reglas.COOKIE, c.post('/plan/', {'plan': 'zz'}).cookies)

    def test_barra_solo_en_demo(self):
        c = self.entrar(self.admin)
        self.assertNotContains(c.get('/dashboard/'), 'Mostrar como')
        with override_settings(DEMO_PLANES=True):
            self.assertContains(c.get('/dashboard/'), 'Mostrar como')

    def test_marca(self):
        c = self.entrar(self.admin)
        for plan in ('start', 'pro'):
            with self.con_plan(plan):
                respuesta = c.get('/dashboard/')
                self.assertContains(respuesta, 'Tu Gimnasio')
                self.assertNotContains(respuesta, 'Bodynamic')
        self.assertContains(c.get('/dashboard/'), 'Bodynamic')
        self.assertEqual(settings.DATOS_GIMNASIO['nombre_fantasia'], 'Bodynamic')


class FuncionesPorPlanTests(BasePlanes):
    AVISO = 'no tiene portal de socios'

    def test_direcciones_excluidas(self):
        urls = {'mis_reservas': (self.socio, 'get'), 'reservas_empleado': (self.recep, 'get'),
                'admin_actividades': (self.admin, 'get'), 'mi_rutina': (self.socio, 'get'),
                'guardar_ultima_rutina': (self.socio, 'post'), 'novedades': (self.recep, 'get'),
                'novedades_leidas': (self.recep, 'post')}
        self.assertEqual(set(urls), set(FUNCION_DE_URL))
        for plan in ('start', 'pro', 'premium'):
            for nombre, (usuario, metodo) in urls.items():
                with self.con_plan(plan):
                    if usuario == self.socio and plan == 'start':
                        continue  # el socio ve el aviso del portal (otra prueba)
                    respuesta = getattr(self.entrar(usuario), metodo)(reverse(nombre))
                    incluida = FUNCION_DE_URL[nombre] in reglas.PLANES[plan]['funciones']
                    bloqueada = respuesta.status_code == 302 and respuesta.url == reverse('dashboard')
                    self.assertEqual(bloqueada, not incluida, f'{plan} {nombre} {respuesta.status_code}')

    def test_socio_en_start_ve_aviso(self):
        c = self.entrar(self.socio)
        with self.con_plan('start'):
            for url in ('/dashboard/', '/socio/mis-pagos/', '/socio/mi-rutina/', '/socio/mi-perfil/'):
                self.assertContains(c.get(url), self.AVISO)
        self.assertNotContains(c.get('/dashboard/'), self.AVISO)

    def test_post_a_mano_no_modifica(self):
        datos = {'destino': 'socio', 'socio_usuario_id': self.socio.id, 'dia': '1', 'nombre_ejercicio': 'Remo'}
        with self.con_plan('pro'):
            for usuario, prefijo in ((self.recep, 'empleado'), (self.admin, 'admin')):
                self.entrar(usuario).post('/dashboard/', {**datos, 'accion': f'{prefijo}_agregar_ejercicio_rutina'})
        self.assertFalse(Ejercicio.objects.exists())
        fichaje = {'accion_profesor': 'iniciar', 'profesor_id': self.recep.id, 'dni_verif': 'mostrador',
                   'password_verif': CLAVE}
        with self.con_plan('start'):
            self.entrar(self.recep).post('/dashboard/', fichaje)
        self.assertFalse(AsistenciaEmpleado.objects.exists())
        self.entrar(self.recep).post('/dashboard/', fichaje)
        self.assertTrue(AsistenciaEmpleado.objects.exists())

    def test_cobro_en_start_no_reserva(self):
        actividad = Actividad.objects.create(nombre='Funcional', requiere_reserva=True)
        plan = Plan.objects.create(nombre='Pase', precio=1000)
        datos = {'accion': 'registrar_cobro', 'dni_socio': self.socio.username, 'plan_id': plan.id,
                 'actividad_id': actividad.id, 'metodo_pago': 'efectivo'}
        alta = {'accion': 'alta', 'dni': '30000099', 'nombre': 'N', 'apellido': 'S', 'actividad_id': actividad.id,
                'plan_id': plan.id}
        with self.con_plan('start'):
            self.entrar(self.recep).post('/dashboard/', datos)
            self.entrar(self.recep).post('/empleado/socios/', alta)
        self.assertEqual(Pago.objects.count(), 2)
        self.assertFalse(Reserva.objects.exists())

    def test_elementos_ocultos(self):
        Usuario.objects.create_user(username='imanol', password=CLAVE, rol='entrenador', first_name='Imanol')
        casos = [
            (self.admin, '/dashboard/', {'Gestionar Rutinas': {'premium'}, 'Ver Clases': {'pro', 'premium'},
                                         'btnCampanaNovedades': {'pro', 'premium'}}),
            (self.recep, '/dashboard/', {'Gestionar Rutinas': {'premium'}, 'Ver Reservas y Clases': {'pro', 'premium'},
                                         'accion_profesor': {'pro', 'premium'},
                                         'btnCampanaNovedades': {'pro', 'premium'}}),
            (self.socio, '/dashboard/', {'Mi Rutina': {'premium'}, 'Mis Reservas': {'pro', 'premium'}}),
            (self.admin, '/admin-panel/empleados/', {'Horas Este Mes': {'pro', 'premium'},
                                                     'Registro de Turnos': {'pro', 'premium'}}),
            (self.recep, '/empleado/perfil/', {'Estado de Turno': {'pro', 'premium'}}),
            (self.recep, '/empleado/socios/', {'name="actividad_id"': {'pro', 'premium'}}),
            (self.recep, '/empleado/pagos/', {'name="actividad_id"': {'pro', 'premium'}}),
        ]
        for usuario, url, textos in casos:
            for plan in ('start', 'pro', 'premium'):
                if usuario == self.socio and plan == 'start':
                    continue
                with self.con_plan(plan):
                    html = self.entrar(usuario).get(url).content.decode()
                for texto, planes in textos.items():
                    self.assertEqual(texto in html, plan in planes, f'{plan} {url} "{texto}"')

    def test_cambiar_de_plan_no_borra(self):
        Rutina.objects.create(socio=self.socio, tipo='personalizada')
        clase = Clase.objects.create(actividad=Actividad.objects.create(nombre='Zumba'))
        socio = Socio.para_usuario(self.socio)
        Reserva.objects.create(socio=socio, clase=clase, fecha_reserva=date.today())
        Novedad.objects.create(titulo='t', mensaje='m', autor=self.admin)
        for plan in ('start', 'pro', 'premium'):
            with self.con_plan(plan):
                for usuario in (self.admin, self.recep, self.socio):
                    self.entrar(usuario).get('/dashboard/')
        self.assertEqual([Rutina.objects.count(), Reserva.objects.count(), Novedad.objects.count()], [1, 1, 1])


class LimiteDeSociosTests(BasePlanes):
    """Con un límite de 2 socios activos (el socio de prueba ya cuenta como 1)."""

    def setUp(self):
        super().setUp()
        self.otro = Usuario.objects.create_user(username='30000002', password=CLAVE, rol='socio')
        self.baja = Usuario.objects.create_user(username='30000003', password=CLAVE, rol='socio', is_active=False)
        self.plan = Plan.objects.create(nombre='Pase', precio=1000)
        self.limite = mock.patch.dict(reglas.PLANES['start'], {'limite': 2})
        self.limite.start()
        self.addCleanup(self.limite.stop)

    def en_start(self):
        return self.con_plan('start')

    def test_alta_con_cupo_lleno(self):
        datos = {'accion': 'alta', 'dni': '30000010', 'nombre': 'N', 'apellido': 'S', 'plan_id': self.plan.id}
        with self.en_start():
            r = self.entrar(self.recep).post('/empleado/socios/', datos, follow=True)
        self.assertFalse(Usuario.objects.filter(username='30000010').exists())
        self.assertFalse(Pago.objects.exists())
        self.assertContains(r, 'Llegaste al límite de 2 socios activos del plan Start')

    def test_reactivar_con_cupo_lleno_y_baja_siempre(self):
        with self.en_start():
            self.entrar(self.recep).post('/empleado/socios/', {'accion': 'toggle_baja', 'socio_id': self.baja.id})
            self.baja.refresh_from_db()
            self.assertFalse(self.baja.is_active)
            self.entrar(self.recep).post('/empleado/socios/', {'accion': 'toggle_baja', 'socio_id': self.otro.id})
            self.otro.refresh_from_db()
            self.assertFalse(self.otro.is_active)
            self.entrar(self.recep).post('/empleado/socios/', {'accion': 'toggle_baja', 'socio_id': self.baja.id})
            self.baja.refresh_from_db()
            self.assertTrue(self.baja.is_active)

    def test_cobro_a_socio_de_baja_con_cupo_lleno(self):
        datos = {'accion': 'registrar_cobro', 'dni_socio': self.baja.username, 'plan_id': self.plan.id,
                 'metodo_pago': 'efectivo'}
        with self.en_start():
            self.entrar(self.recep).post('/dashboard/', datos)
        self.baja.refresh_from_db()
        self.assertFalse(self.baja.is_active)
        self.assertFalse(Pago.objects.exists())

    def test_confirmar_pago_de_socio_de_baja_con_cupo_lleno(self):
        pago = Pago.objects.create(socio=Socio.para_usuario(self.baja), plan=self.plan, monto=1000,
                                   estado=Pago.PENDIENTE, metodo_pago='transferencia')
        with self.en_start():
            self.entrar(self.recep).post('/empleado/pagos/', {'accion': 'confirmar_pago', 'pago_id': pago.id})
        pago.refresh_from_db()
        self.baja.refresh_from_db()
        self.assertEqual(pago.estado, Pago.PENDIENTE)
        self.assertFalse(self.baja.is_active)

    def test_socio_activo_cobra_con_cupo_lleno(self):
        datos = {'accion': 'registrar_cobro', 'dni_socio': self.otro.username, 'plan_id': self.plan.id,
                 'metodo_pago': 'efectivo'}
        with self.en_start():
            self.entrar(self.recep).post('/dashboard/', datos)
        self.assertEqual(Pago.objects.count(), 1)

    def test_premium_no_tiene_limite(self):
        datos = {'accion': 'alta', 'dni': '30000011', 'nombre': 'N', 'apellido': 'S'}
        self.entrar(self.recep).post('/empleado/socios/', datos)
        self.assertTrue(Usuario.objects.filter(username='30000011').exists())

    def test_el_padron_muestra_el_cupo_y_no_cuenta_superusuarios(self):
        Usuario.objects.create_superuser('root', 'r@e.com', CLAVE)
        with self.en_start():
            self.assertContains(self.entrar(self.recep).get('/empleado/socios/'), 'Socios activos: 2 de 2')


class PortadaTests(BasePlanes):
    def seccion(self):
        html = self.client.get('/').content.decode()
        return html[html.index('id="planes"'):html.index('id="clientes"')]

    def test_portada_planes(self):
        texto = self.seccion()
        for esperado in ('Hasta 200 socios activos', 'Hasta 600 socios activos', 'Padrón de socios',
                         'Novedades para los socios', 'Rutinas digitales', 'Socios ilimitados',
                         'Sedes ilimitadas (Próximamente)', 'Reportes financieros consolidados (Próximamente)',
                         'Consultar Plan Start', 'Consultar Plan Pro', 'Consultar Plan Premium', 'Armar Plan a Medida'):
            self.assertIn(esperado, texto)
        for prohibido in ('PWA', 'Plan Inicial', 'sedes ilimitadas</li>', 'exportación PDF'):
            self.assertNotIn(prohibido, texto)
        pro = texto[texto.index('Plan Pro'):texto.index('Plan Premium')]
        self.assertNotIn('Marca Blanca', pro)


class HallazgosDeLaRevisionTests(BasePlanes):
    def test_socio_no_crea_rutinas_en_pro(self):
        c = self.entrar(self.socio)
        datos = {'dia': 'lunes', 'nombre_ejercicio': 'Remo', 'ejercicio_id': '1'}
        with self.con_plan('pro'):
            for accion in ('agregar_ejercicio_custom', 'editar_ejercicio_custom', 'eliminar_ejercicio_custom'):
                c.post('/dashboard/', {**datos, 'accion': accion})
        self.assertFalse(Rutina.objects.exists() or Ejercicio.objects.exists())
        with self.con_plan('premium'):
            c.post('/dashboard/', {**datos, 'accion': 'agregar_ejercicio_custom'})
        self.assertTrue(Ejercicio.objects.exists())

    def test_el_limite_no_se_salta_desde_gestion_de_personal(self):
        otro = Usuario.objects.create_user(username='30000002', password=CLAVE, rol='socio')
        baja = Usuario.objects.create_user(username='30000003', password=CLAVE, rol='socio', is_active=False)
        staff = Usuario.objects.create_user(username='profe', password=CLAVE, rol='entrenador')
        c = self.entrar(self.admin)
        with self.con_plan('start'), mock.patch.dict(reglas.PLANES['start'], {'limite': 2}):
            self.assertEqual(c.post('/admin-panel/empleados/', {'accion': 'toggle_baja', 'empleado_id': baja.id}).status_code, 404)
            c.post('/admin-panel/empleados/', {'accion': 'alta', 'username': '30000050', 'rol': 'socio',
                                              'password': 'Clave-Larga-987', 'nombre': 'X', 'apellido': 'Y'})
            c.post('/admin-panel/empleados/', {'accion': 'editar', 'empleado_id': staff.id, 'rol': 'socio',
                                              'nombre': 'P', 'apellido': 'Q', 'email': ''})
            self.assertEqual(c.post('/admin-panel/empleados/', {'accion': 'editar', 'empleado_id': otro.id,
                                                               'rol': 'admin', 'nombre': 'a', 'apellido': 'b'}).status_code, 404)
        baja.refresh_from_db()
        staff.refresh_from_db()
        otro.refresh_from_db()
        self.assertFalse(baja.is_active)
        self.assertFalse(Usuario.objects.filter(username='30000050').exists())
        self.assertEqual((staff.rol, otro.rol), ('entrenador', 'socio'))
        # el flujo normal de personal sigue funcionando
        c.post('/admin-panel/empleados/', {'accion': 'alta', 'username': '20000001', 'rol': 'recepcion',
                                          'password': 'Clave-Larga-987', 'nombre': 'N', 'apellido': 'M'})
        self.assertEqual(Usuario.objects.get(username='20000001').rol, 'recepcion')

    def test_comprobante_del_socio_queda_en_el_portal(self):
        with self.con_plan('start'):
            self.assertContains(self.entrar(self.socio).get('/pagos/1/comprobante/'), 'no tiene portal de socios')

    def test_cookie_no_exige_https_en_http(self):
        with override_settings(DEMO_PLANES=True, DEBUG=False):
            respuesta = self.entrar(self.admin).post('/plan/', {'plan': 'pro'})
        self.assertEqual(respuesta.cookies[reglas.COOKIE]['secure'], '')

    def test_plan_con_espacios_y_mayusculas(self):
        with override_settings(PLAN=' PRO '):
            self.assertEqual(reglas.plan_actual(RequestFactory().get('/')), 'pro')

    def test_cookie_invalida_con_plan_valido_queda_el_configurado(self):
        peticion = RequestFactory().get('/')
        peticion.COOKIES[reglas.COOKIE] = 'zz'
        with override_settings(PLAN='pro', DEMO_PLANES=True):
            self.assertEqual(reglas.plan_actual(peticion), 'pro')

    def test_el_pago_confirmado_con_cupo_lleno_no_activa_membresia(self):
        baja = Usuario.objects.create_user(username='30000003', password=CLAVE, rol='socio', is_active=False)
        Usuario.objects.create_user(username='30000002', password=CLAVE, rol='socio')
        plan = Plan.objects.create(nombre='Pase', precio=1000)
        pago = Pago.objects.create(socio=Socio.para_usuario(baja), plan=plan, monto=1000, estado=Pago.PENDIENTE)
        with self.con_plan('start'), mock.patch.dict(reglas.PLANES['start'], {'limite': 2}):
            self.entrar(self.recep).post('/empleado/pagos/', {'accion': 'confirmar_pago', 'pago_id': pago.id})
        pago.refresh_from_db()
        self.assertIsNone(pago.membresia)
