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
