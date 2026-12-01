# Planes de GymTrack: Start, Pro y Premium

Fecha: 1/12/2026 · Estado: aprobado

## Para qué

Poder mostrar y ofrecer los tres planes, viendo cómo funciona el sistema en cada uno, con un solo código.

## Enfoques considerados

| Enfoque | A favor | En contra | Resultado |
|---|---|---|---|
| A. Un código y una configuración de plan, con selector para demostraciones | Cada arreglo sirve a los tres; se muestran en la misma página; subir de plan conserva los datos | Quien reciba el código recibe todas las funciones | **Elegido** |
| B. Tres carpetas | Cada plan se entrega por separado | Cada cambio se hace tres veces; en la cuenta gratuita se publica uno solo | Descartado |
| C. Tres ramas de Git | Una sola carpeta | Mismo trabajo triple y más confuso de mostrar | Descartado |

## Qué incluye cada plan

| Función | Start | Pro | Premium |
|---|---|---|---|
| Límite de socios activos | 200 | 600 | Sin límite |
| Ingreso por DNI, caja, regla de mora, padrón | Sí | Sí | Sí |
| Portal del socio (inicio, pagos, perfil, comprobantes) | No | Sí | Sí |
| Reservas y actividades | No | Sí | Sí |
| Fichaje de profesores | No | Sí | Sí |
| Novedades (campana) | No | Sí | Sí |
| Rutinas, del socio y del personal | No | No | Sí |

- En todos los planes: gestión de empleados, membresías y precios, recuperar contraseña, textos legales y Botón de Arrepentimiento.
- Premium es el sistema tal como está hoy.

## Comportamiento

- La configuración `GYMTRACK_PLAN` (`start`, `pro` o `premium`) va en el `.env`. Si falta, es `premium`, así la página actual no cambia.
- Lo que un plan no incluye no aparece: botones, tarjetas, menús ni campana. Si alguien escribe la dirección o envía el formulario a mano, se lo devuelve al panel con un aviso.
- En el plan Start, un socio que inicia sesión ve un aviso de que el gimnasio no tiene portal de socios.
- Al llegar al límite no se pueden dar altas ni reactivar socios; se muestra un aviso. Los socios existentes siguen funcionando.
- Cambiar de plan no borra datos.
- Nombre del cliente: en Start y Pro el sistema muestra "GymTrack × Tu Gimnasio" (barra superior, barra inferior y textos legales internos) en lugar de Bodynamic. Premium muestra Bodynamic, como hoy.

## Modo demostración

- `GYMTRACK_DEMO_PLANES=True` muestra una barra "Mostrar como: Start · Pro · Premium" en las pantallas con sesión iniciada.
- La elección vale solo para esa sesión: no afecta a otros usuarios.
- Apagado (por defecto) no hay barra y manda `GYMTRACK_PLAN`. Así se instala a un cliente.

## Portada

Las tarjetas de planes se ajustan a la tabla: conservan sus nombres (Start, Pro, Premium) y cada una lista lo que incluye. El Plan a Medida queda igual. Premium no anunciará funciones que no existen (sedes y reportes consolidados se marcan "Próximamente").

## No incluye

- Configurar el nombre, logo y datos de cada cliente (marca blanca). En Start y Pro solo se usa el genérico "Tu Gimnasio".
- Varios gimnasios en una misma instalación.
- Cobro de las suscripciones.
- Generar una copia recortada del código para entregar.

## Criterios de éxito

- Con cada plan se ven y funcionan solo las funciones de la tabla, para los tres roles.
- En Premium todo funciona igual que hoy.
- Las funciones excluidas no se pueden usar escribiendo la dirección.

## A criterio de quien lo programe

Cómo organizar la comprobación de funciones, los textos de los avisos y el diseño de la barra, manteniendo el estilo actual.
