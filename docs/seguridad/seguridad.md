# 04. Seguridad y gestión de sesiones

## 1. Identidad y autorización

La identidad global (`usuarios`) es distinta de una membresía (`usuario_empresas`). La membresía determina empresa, rol, área y vínculo laboral. `auth_user` valida tipo, firma, expiración e identidad del JWT, consulta las autorizaciones activas y reconstruye el contexto. `current_user`, `require_admin`, `require_global_admin` y las dependencias específicas del módulo delimitan las operaciones. Un rol Admin no concede por sí mismo administración global.

La contraseña se almacena como hash bcrypt, no texto plano. El código limita el tamaño a 72 bytes UTF-8 al verificar y crear/restablecer claves. No introducir contraseñas ni tokens en parámetros URL, logs, capturas o documentos. En el cliente, mantener el token en memoria o almacenamiento seguro según la plataforma.

## 2. JWT versionado (SEG-002)

Configuración: HS256, SECRET de al menos 32 bytes UTF-8 y duraciones positivas. Los valores por defecto del código son 60 minutos de acceso y 5 de selección; las duraciones reales dependen del entorno. No usar una clave de ejemplo ni compartirla entre ambientes de prueba y producción.

En el login con contraseña válida se captura `membership_versions`, mapa por empresa con ID de membresía y versión. Los JWT de selección y de acceso incluyen `global_session_version` y esa captura. El de acceso añade `empresa_id` y `company_session_version`. La API comprueba el identificador y la versión de cada membresía utilizada. El mapa no se amplía al cambiar de empresa, por lo que una nueva autorización o membresía recreada requiere login nuevo.

| Operación | Contador global | Contador empresarial |
|---|---|---|
| Restablecer contraseña | +1 | Sin cambio |
| Desactivar o reactivar cuenta global | +1 cada transición | Sin cambio |
| Alternar membresía | Sin cambio | +1 solo empresa objetivo |
| Baja laboral efectiva de operativo/admin | Sin cambio | +1 membresías vinculadas de la empresa |
| Repetir baja laboral o reactivar personal | Sin cambio | Sin cambio |

Los cambios de estado y contraseña incrementan el contador en la sentencia de actualización; la baja laboral actualiza registro y contador vinculado en la misma transacción. Mientras una cuenta está inactiva puede recibirse 401 genérico; mientras una membresía o vínculo laboral no está autorizado, 403. Tras reactivarlos, el JWT anterior no coincide con la versión y devuelve 401. La sesión de otra empresa no afectada sigue válida hasta expiración o revocación propia. Los JWT anteriores a la introducción del esquema de versiones se rechazan.

El cambio de empresa revalida origen y destino, preservando la captura inicial. No es un mecanismo de cierre de sesión anterior. No existe revocación individual por dispositivo ni endpoint de logout en los routers revisados; el cliente debe descartar sus credenciales al salir. Los JWT firmados no están cifrados: no incluir datos fiscales, contraseñas ni información confidencial en sus claims.

## 3. Privacidad y errores (SEG-003)

El manejador `validation_exception_handler` en `main.py` captura `RequestValidationError`. Devuelve HTTP 422 y una lista con `loc`, `msg`, `type`; omite `input`, `ctx`, `url` y el cuerpo original. Los mensajes se seleccionan de una lista fija; los tipos desconocidos son genéricos. Los nombres de campos se filtran por `_PUBLIC_VALIDATION_FIELDS` y se conserva el índice válido de una lista. Las demás ubicaciones se muestran como `<campo>`. Ampliar la lista únicamente con nombres de campos públicos al incorporar módulos.

Ejemplo de respuesta sanitizada:

```json
{"detail":[{"loc":["body","nss"],"msg":"Campo obligatorio.","type":"missing"}]}
```

No se expone NSS, RFC ni dirección a técnicos en la consulta limitada. No otorgar acceso a los endpoints de gestión de Personal por requerir esa consulta en otros módulos. Los endpoints de Health no devuelven DSN ni credenciales.

## 4. Riesgos y controles pendientes

| Riesgo / límite | Acción requerida |
|---|---|
| Railway ejecutando una versión previa | Desplegar todas las instancias con el mismo contrato JWT; no dar por activa esta protección en producción hasta verificar |
| SQL directo o futuras modificaciones de rol, área o privilegio | Incrementar versión correspondiente en la transacción; no reducir contadores; evaluar mecanismos centralizados |
| Desactivar/reactivar empresa o catálogos | Revisar propagación de revocación y reglas en nuevos endpoints |
| Operación ya autorizada en curso | La revocación no cancela retroactivamente trabajos iniciados; revisar concurrencia de operaciones críticas |
| Logs de PostgreSQL y errores personalizados fuera de 422 | Revisar mensajes de excepciones y logging, restringir acceso a logs; la sanitización actual no los cubre |
| Routers Almacén, Producción, Montaje y Reportes | Revisar que usen el nuevo contexto y no emitan/decodifiquen JWT por fuera del mecanismo |
| Exposición de secretos o sesiones de prueba | Rotar credenciales potencialmente expuestas antes del lanzamiento, desactivar cuentas ficticias al terminar |
| Swagger/OpenAPI | Revisar el esquema 422 publicado y la estrategia de acceso a documentación en producción |

No se declara auditoría de seguridad integral. El límite de autorización por área no equivale a una restricción exclusiva al COPE laboral del técnico; el alcance actual de consulta es su área y sus COPE autorizados.

**Referencias:** `routers/auth.py`, `routers/users.py`, `routers/personal.py`, `db/models/user.py` y `main.py` actualizado; pruebas de sesión y validación de errores.
