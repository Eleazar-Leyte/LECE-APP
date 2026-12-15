# 03. Referencia de API

## 1. Convenciones

API local: `http://127.0.0.1:8000`; URL Railway registrada: `https://lece-app-production.up.railway.app` (sin nueva comprobación de disponibilidad). Swagger en `/docs` y contrato generado en `/openapi.json`. La API declara versión 2.0.0. Los endpoints protegidos utilizan `Authorization: Bearer <access_token>`. En ejemplos, los tokens son marcadores; no publicar valores reales. JSON salvo el login, que usa formulario URL-encoded. Codificar UTF-8. Para consultas con COPE usar codificación URL de parámetros.

## 2. Autenticación (5 operaciones)

| Método y ruta | Entrada y salida |
|---|---|
| POST `/login` | Formulario `username`, `password`, `grant_type=password` opcional. Devuelve token de acceso o de selección y empresas autorizadas. |
| POST `/login/select-company` | Bearer de selección y JSON `empresa_id`. Devuelve token de acceso y contexto. |
| GET `/login/companies` | Bearer de acceso; empresas disponibles dentro de la sesión original. |
| POST `/login/switch-company` | Bearer de acceso y JSON `empresa_id`; emite token de acceso del destino. |
| GET `/login/me` | Bearer de acceso; contexto actual validado. |

Una empresa: `requires_empresa_selection=false`, `access_token`, `user_info`, `empresas`, `token_type=bearer`. Varias empresas: `requires_empresa_selection=true`, `selection_token`, `empresas`, `token_type=bearer`. Sin autorización: HTTP 403. No usar el token de selección para otros módulos. La respuesta de login excluye campos None. `user_info` incluye id, username, name, rol, empresa_id, empresa_nombre, area, area_name, cope y es_admin_global; `/login/me` usa `id_area` y agrega los vínculos laborales. Los campos de versión y la contraseña hasheada no se serializan como campos públicos.

Ejemplo de selección (cuerpo JSON, empresa ficticia de referencia):

```json
{"empresa_id": 1}
```

El cliente debe confirmar la selección antes de abrir el menú. Al cambiar de empresa, reemplazar token y contexto juntos, y limpiar vistas con datos de la empresa anterior. El token anterior puede seguir válido para su contexto original hasta expirar o revocarse. Swagger no resuelve automáticamente toda la selección en dos etapas; usar un cliente que maneje los dos tipos de JWT.

## 3. Usuarios (11 operaciones)

| Método y ruta | Acceso y propósito |
|---|---|
| GET `/users/` | Admin; cuentas de empresa activa y estado de membresía |
| GET `/users/personal_disponible` | Admin; colaboradores activos sin vínculo de cuenta |
| POST `/users/` | Admin; crea identidad y membresía de empresa activa (201) |
| PUT `/users/{id_usuario}/reset-password` | Admin; restablece cuenta no Admin, de una sola membresía |
| PUT `/users/{id_usuario}/toggle-status` | Admin; alterna estado de membresía |
| GET `/users/global` | Administración global; identidades y totales |
| GET `/users/global/companies` | Administración global; empresas |
| GET `/users/global/{id_usuario}/memberships` | Administración global; membresías de cuenta |
| POST `/users/global/{id_usuario}/memberships` | Administración global; asigna empresa (201) |
| PUT `/users/global/{id_usuario}/toggle-status` | Administración global; alterna estado de cuenta |
| PUT `/users/global/{id_usuario}/reset-password` | Administración global; restablece contraseña de cuenta |

Altas de usuario: `nombre`, `usuario`, `password`, `rol`, `id_area`, `id_personal_admin` o `id_personal_operativo` (según rol). Nombre y usuario: 1–50 caracteres sin blancos extremos; password mínimo 8 caracteres y máximo 72 bytes UTF-8. Los roles admitidos son Admin, Personal Administrativo y Personal Técnico. Área obligatoria para roles no Admin; vínculo administrativo u operativo obligatorio según corresponda. El colaborador debe estar activo, en la empresa/área y sin otro vínculo. Solo administrador global puede crear Admin; se protege la cuenta global contra estas modificaciones. El reset empresarial no admite objetivos Admin ni cuentas con varias membresías, incluso si algunas están inactivas. La asignación de empresa exige `empresa_id`, `rol` y los vínculos que correspondan. Reset: `{"nueva_password":"<contraseña nueva>"}`. No existe una ruta documentada de cambio de contraseña propio ni de eliminación de membresía en este router.

Los `toggle-status` alternan el estado; no repetirlos automáticamente ante un timeout sin consultar el estado real. El estado administrativo de usuario/membresía no siempre refleja la inactividad de un colaborador vinculado; la autorización real verifica además dicha condición.

## 4. Personal (20 operaciones)

| Método y ruta | Acceso / función |
|---|---|
| GET `/personal/areas` | Tres roles; áreas autorizadas |
| GET `/personal/areas/{area_id}/copes` | Tres roles; COPE autorizados |
| GET `/personal/puestos` | Admin y Personal Administrativo; filtro `tipo` opcional |
| GET `/personal/` | Tres roles; `area_id`, `cope` obligatorios; `incluir_inactivos` opcional |
| POST `/personal/` | Gestión operativa; alta |
| POST `/personal/importar-excel` | Gestión operativa; lista JSON, una transacción |
| GET `/personal/operativo/{id_personal}` | Gestión operativa; detalle |
| PUT `/personal/operativo/{id_personal}` | Gestión operativa; actualización |
| PATCH `/personal/operativo/{id_personal}/estado` | Gestión operativa; baja/reactivación |
| DELETE `/personal/{id_personal}` | Gestión operativa; baja lógica compatible Desktop |
| GET `/personal/admin` | Admin; lista por empresa |
| POST `/personal/admin` | Admin; alta |
| GET `/personal/admin/{id_personal}` | Admin; detalle |
| PUT `/personal/admin/{id_personal}` | Admin; actualización |
| PATCH `/personal/admin/{id_personal}/estado` | Admin; baja/reactivación |
| GET `/personal/directivos` | Admin; lista por empresa |
| POST `/personal/directivos` | Admin; alta (201) |
| GET `/personal/directivos/{id_personal}` | Admin; detalle |
| PUT `/personal/directivos/{id_personal}` | Admin; actualización |
| PATCH `/personal/directivos/{id_personal}/estado` | Admin; baja/reactivación |

Gestión operativa = Admin (áreas autorizadas de empresa activa) o Personal Administrativo (área propia). Los técnicos solo consultan catálogos geográficos y personal activo de su área; `nss`, `rfc` y `direccion` aparecen nulos, y no pueden incluir inactivos. Las listas administrativas/directivas aceptan `area_id` e `incluir_inactivos` opcionales. La empresa se deriva de la sesión, no de un valor de alta suministrado por el cliente. El cambio de área de un colaborador vinculado requiere coordinar primero su membresía y se bloquea con 409.

### Contratos de alta y actualización

| Tipo | Obligatorios | Opcionales |
|---|---|---|
| Operativo | apellido_paterno, apellido_materno, nombre, id_puesto, id_area, cope, nss, rfc | expediente_tecnico_cobre, expediente_tecnico_fo, direccion; id legado no usado para insertar |
| Administrativo | apellido_paterno, apellido_materno, nombre, id_puesto, id_area, correo | telefono, extension, direccion |
| Directivo | nombre, apellido_paterno, id_area; al menos puesto o id_puesto | apellido_materno, telefono, correo |

Los IDs son positivos. Operativo: apellidos hasta 50, nombre hasta 100, COPE y expedientes hasta 50, NSS/RFC hasta 20 caracteres no vacíos. Admin: correo hasta 100, teléfono 20, extensión 10. Directivo: nombres y puesto hasta 100, teléfono 15, correo 100. En Directivo el catálogo prevalece si se envía `id_puesto`. La API valida empresa, geografía y tipo de puesto; el formato fiscal completo no está certificado. El estado se modifica mediante JSON `{"estado": false}` o `true`. Importación masiva: enviar lista de objetos de PersonalCreate, no un archivo Excel al endpoint; la UI debe convertirlo y preservar ceros iniciales. Si falla una fila, se revierte todo el lote y se indica su posición cuando corresponde.

## 5. Salud y errores

| Método y ruta | Resultado |
|---|---|
| GET `/health` | HTTP 200 si responde la API |
| GET `/health/db` | HTTP 200 si las cuatro bases responden y coinciden sus nombres; 503 si hay degradación |

| HTTP | Interpretación para los clientes |
|---|---|
| 400 | Solicitud incompatible con reglas de negocio |
| 401 | Credenciales inválidas, JWT vencido o sesión revocada; solicitar login cuando corresponda |
| 403 | Operación/empresa/área no autorizada; no insistir con el mismo contexto |
| 404 | Recurso inexistente o fuera del alcance autorizado |
| 409 | Conflicto o restricción de integridad |
| 422 | Validación de entrada; mostrar mensajes sanitizados por campo |
| 500 / 503 | Error interno o servicio no disponible; informar sin mostrar detalles técnicos |

La respuesta 422 conserva `detail` como lista de objetos `loc`, `msg`, `type`. Otros HTTPException conservan su comportamiento; no asumir que todos los errores tienen una lista. El cliente no debe imprimir un token o la solicitud completa al informar una falla.

**Cobertura:** 5 Auth + 11 Users + 20 Personal + 2 Health = 38 operaciones documentadas. Los demás routers están registrados, pero no se inventan sus endpoints ni permisos. Fuente: routers del paquete JWT, modelos y `main.py` actualizado.
