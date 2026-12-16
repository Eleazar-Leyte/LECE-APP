# Fase 31 — Login multiempresa de Desktop

## Primera entrega: pasos 31.1 a 31.4

Se conserva `LoginUI`, su logotipo y el diseño de tarjetas. El controlador delega las peticiones en `AuthClient` y usa un diálogo de selección de Qt cuando el servidor solicita elegir empresa.

- `POST /login`: credenciales en formulario; una empresa genera acceso directo, varias empresas generan un token de selección.
- `POST /login/select-company`: recibe el ID de la empresa y el token temporal en la cabecera Authorization. Solo una respuesta de acceso válida abre el menú.
- Contexto `usuario_actual`: conserva `name`, `rol`, `area`, `area_name`, `access_token`; añade identidad, empresa activa, COPE, vínculos de personal, indicador global y empresas autorizadas. El área puede ser nula. La lista de empresas es informativa, no otorga permisos.
- El encabezado presenta empresa activa, área geográfica, rol y administración global si corresponde. Los permisos del menú no cambian. La autorización efectiva corresponde al backend.
- Los tokens se mantienen en memoria; se limpia el campo de contraseña tras la petición. No se imprimen respuestas de autenticación ni errores internos. Timeout de conexión 5 s y lectura 15 s; las solicitudes siguen siendo síncronas en esta entrega.

## Validación

`python -m unittest discover -s desktop/tests -p test_auth_client.py -v` desde la raíz. Pruebas del cliente con HTTP simulado; no requieren Qt ni PostgreSQL. La prueba visual con PyQt6 y FastAPI local permanece pendiente hasta la instalación.

## Pendientes de esta fase

Cambio de empresa desde el menú, retorno al Login y limpieza del contexto al cerrar sesión, gestión centralizada de expiración/revocación en los demás controladores y adaptación de sus contratos. No utilizar los módulos todavía no revisados para operaciones reales multiempresa. El encabezado no convierte a los módulos heredados en módulos seguros.

## Incidencia de infraestructura INC-001

Railway presentó `ImportError: libpq.so.5` al importar psycopg2. Se añadió libpq5 a los paquetes del contenedor mediante Railpack y se eliminó la distribución duplicada psycopg2-binary de requirements.txt. Arranque de Uvicorn en puerto 8080 confirmado por el usuario. `/health/db` devolvió `status: ok` y las cuatro conexiones con `connected: true` y `database_valid: true`. No equivale a una validación de todos los routers de producción.

## Corrección de integración de la fase 31

Las diez pruebas simuladas originales pasaron en el entorno del usuario. La prueba gráfica confirmó acceso directo para una cuenta administrativa territorial, pero la selección empresarial y las solicitudes protegidas de Personal devolvieron HTTP 401. No se ha confirmado la causa del rechazo del JWT en el servidor.

- Se reemplaza QInputDialog por una selección integrada en LoginUI, con el mismo logotipo, tipografía y colores. El usuario puede volver al formulario sin reutilizar el token temporal.
- Se utiliza autenticación Bearer explícita mediante requests.auth.AuthBase. Esto evita una posible sustitución del encabezado por credenciales de netrc. No se desactivan proxies ni la validación TLS.
- Antes de abrir el menú se verifica el acceso con GET /login/me y se comprueba identidad, empresa, rol, área y permiso global. Se conserva la URL normalizada en el contexto.
- Personal utiliza esa URL y autenticación explícita. Se evita iniciar una consulta de COPE mientras se están cargando las áreas o si la carga falla. No se cambia el contrato de escritura ni se adapta todavía la totalidad del módulo Personal.
- Los errores HTTP muestran la etapa, el código y únicamente mensajes de autenticación conocidos, sin revelar tokens ni cuerpos arbitrarios en la ruta corregida.
- 13 pruebas del cliente aprobadas en el entorno de preparación: las 10 originales adaptadas y 3 nuevas (preparación de Bearer con netrc simulado, verificación de sesión y rechazo de sesión inconsistente). Sintaxis comprobada. Pruebas reales con PyQt6 y FastAPI pendientes en el entorno del usuario.

Esta actualización no modifica FastAPI, Railway, las bases de datos ni la duración de los JWT. Si persiste un 401, registrar el mensaje exacto de la interfaz y el método, ruta y estado HTTP de la terminal Uvicorn, sin contraseñas ni tokens.

## Pasos 31.5 y 31.6 — Cambio de empresa y cierre local de sesión

Base de integración: commit dc6d82c. El usuario confirmó el funcionamiento visual del Login y Personal tras la corrección y 13/13 pruebas en Windows. El primer resultado con dos fallos correspondía a la versión anterior de las pruebas.

- El botón Cambiar empresa se muestra si la sesión recibió más de una empresa. Se consulta GET /login/companies y se presentan solo destinos distintos de la empresa activa, usando un menú con la paleta de Qt. No se codifican empresas ni roles de destino en la interfaz.
- POST /login/switch-company usa el JWT de origen y el identificador elegido. Se valida la identidad y la empresa de destino con GET /login/me antes de construir y activar un menú nuevo. Un cambio fallido no reemplaza el contexto; se vuelve a verificar la sesión de origen.
- Login conserva la propiedad de la sesión, incluidos los menús que reconstruyen los controladores al regresar. El contexto es un diccionario compatible con los controladores existentes. Al sustituirlo o cerrar sesión se retiran el token y las autorizaciones de la instancia anterior; un menú que intente reutilizarla no se activa.
- Cerrar sesión regresa al Login sin terminar QApplication. No existe un endpoint de logout en el contrato actual: el descarte local no revoca en el servidor JWT previamente emitidos.
- El menú verifica GET /login/me antes de abrir módulos y de iniciar cambios de empresa. Si ese endpoint devuelve 401/403 o un contexto inconsistente, vuelve a Login. Los errores de red no se confunden con una revocación. Un temporizador de 15 segundos consulta exp localmente para cerrar la sesión expirada mientras el menú está visible; no valida firmas, no autoriza y no sustituye la verificación del servidor.
- Las transiciones desde el menú se bloquean si se detectan otras ventanas visibles o QThreads de controladores conocidos en ejecución. Personal evita nuevas solicitudes desde una ventana cerrada o un contexto sin token, y evita regresar mientras se cargan las áreas. Los demás controladores aún conservan sus mecanismos anteriores de solicitudes y copia de tokens: no se afirma que todas las tareas internas puedan cancelarse, ni que la revocación sea centralizada dentro de cada módulo. Esa adaptación sigue pendiente en las fases por módulo. No realizar operaciones reales con los módulos sin revisar.
- Las solicitudes de autenticación siguen siendo síncronas y conservan sus límites de tiempo. No se alteran los permisos de FastAPI, JWT, Railway ni PostgreSQL.

Validación de preparación: 21/21 pruebas del cliente con HTTP simulado (13 previas y 8 nuevas) y compilación sintáctica. PyQt6 no disponible en el entorno de preparación: pendiente validar la navegación real en Windows. Probar cambio TEICO/LECE, retorno a menú tras Personal y cierre de sesión/reingreso, sin escrituras. Las 16 pruebas de backend fueron aprobadas anteriormente y no se repitieron para esta entrega.

## Optimización del selector empresarial (31.5)

Se sustituye el botón que consultaba `/login/me` y `/login/companies` antes de abrir un QMenu por un QComboBox integrado en el encabezado. La lista se obtiene del contexto validado en el último login o cambio empresarial; abrir el selector no genera solicitudes HTTP. Puede estar desactualizada: no es una fuente de autorización. Seleccionar una empresa distinta inicia un QThread con POST `/login/switch-company` y GET `/login/me` para el nuevo token. Si se rechaza el cambio, se revalida la sesión de origen antes de decidir si se conserva o se cierra. La interfaz mantiene el nombre de la empresa activa mientras aparece el estado de carga; durante la transición se deshabilitan selector, tarjetas y cierre de sesión y se impide cerrar la ventana del menú. Se conservan los controles de tareas/ventanas pendientes y el ciclo de sesión existente. No se modifica la autenticación ni la duración del JWT. Las 21 pruebas de AuthClient anteriores se ejecutaron correctamente; la sintaxis de ambos archivos fue comprobada. No se ha ejecutado la GUI ni medido la latencia real; la integración del hilo y señal requiere prueba visual.


## Refinamiento visual del menú

Se reorganiza `MainMenuUI` en dos filas: identidad y datos de sesión arriba, selector de empresa y cierre de sesión abajo. La empresa aparece una sola vez. En sesiones de una sola empresa se muestra el nombre como texto, sin selector interactivo. Se conserva el contrato de `MenuAdmin`, las tarjetas autorizadas y el cambio asíncrono mediante QThread. El rediseño no modifica las peticiones HTTP ni la autorización.

El menú adopta colores según la paleta de Qt, una grilla de hasta cuatro columnas y estados visibles de foco, espera y deshabilitación. Se conserva la foto de perfil, con iniciales como alternativa. La guía de diseño para los siguientes módulos está en `docs/ui_ux/guia_diseno.md`.

Validación de esta entrega: sintaxis y revisión de compatibilidad del controlador. La presentación real en PyQt6 debe verificarse en el equipo de desarrollo; no se midió latencia.
