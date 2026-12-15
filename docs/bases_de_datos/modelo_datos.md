# 02. Modelo de datos e integridad

## 1. Servicios y conexiones

| Nombre lógico en Python | Base real | Variable de entorno |
|---|---|---|
| Personal | `Personal` | `DB_PERSONAL_URL` |
| Áreas | `areas` | `DB_AREAS_URL` |
| Almacen_construcción | `almacen_construccion` | `DB_ALMACEN_URL` |
| Producción | `produccion` | `DB_PRODUCCION_URL` |

`DatabaseManager` obtiene la URL del entorno, abre conexión con timeout de 10 s y utiliza `RealDictCursor`. Su contexto de cursor hace commit o rollback; transforma `IntegrityError` en HTTP 409 y otros errores de PostgreSQL en 500, o 503 al fallar la conexión. El contexto exterior cierra la conexión. Las relaciones entre bases no pueden implementarse como claves foráneas PostgreSQL ordinarias; se validan desde la API.

## 2. Base Personal (9 tablas)

| Tabla | Identidad y relación principal |
|---|---|
| `empresas` | PK id; nombre único; estado |
| `areas` | PK id; nombre único; espejo geográfico de `areas_trabajo` |
| `puestos` | PK id; nombre, tipo y estado |
| `empresa_puestos` | PK (empresa_id, puesto_id); autoriza puestos por empresa |
| `personal_o` | PK id; empresa, puesto, área, COPE; NSS y RFC obligatorios |
| `personal_admin` | PK id; empresa, puesto, área; correo único por empresa |
| `personal_directivo` | PK id; empresa, área, puesto descriptivo o catálogo |
| `usuarios` | PK id; usuario único global, hash de contraseña, estado, es_admin_global, session_version |
| `usuario_empresas` | PK id; UNIQUE (usuario_id, empresa_id); rol, estado, área, vínculos laborales, session_version |

```mermaid
erDiagram
    empresas ||--o{ empresa_puestos : autoriza
    puestos ||--o{ empresa_puestos : pertenece
    empresas ||--o{ personal_o : emplea
    empresas ||--o{ personal_admin : emplea
    empresas ||--o{ personal_directivo : emplea
    areas ||--o{ personal_o : ubica
    areas ||--o{ personal_admin : ubica
    areas ||--o{ personal_directivo : ubica
    usuarios ||--o{ usuario_empresas : obtiene
    empresas ||--o{ usuario_empresas : autoriza
    personal_o o|--o{ usuario_empresas : vinculo_opcional
    personal_admin o|--o{ usuario_empresas : vinculo_opcional
```

Las relaciones compuestas de membresía con personal impiden enlazar un colaborador de otra empresa. Los colaboradores deben tener un puesto autorizado por su empresa (directivos pueden usar descripción sin catálogo). La aplicación evita asignar dos vínculos laborales a la misma membresía y evita duplicar cuentas vinculadas a un colaborador; la unicidad del vínculo requiere revisar su refuerzo en PostgreSQL. No hay vínculo de usuario con `personal_directivo` en el diseño actual. Las columnas antiguas de rol/área/vínculo en `usuarios` permanecen por compatibilidad; la membresía es la fuente de autoridad empresarial.

Campos relevantes de `personal_o`: apellidos y nombres, `id_puesto`, `id_area`, `Cope`, `Expediente Técnico Cobre`, `Expediente Técnico F.O.`, `N.S.S.`, `R.F.C.`, `Dirección`, `empresa_id`, `estado` y fechas de auditoría. Los identificadores SQL con espacios, mayúsculas o puntos requieren comillas dobles. NSS/RFC no admiten NULL y la API rechaza blancos; no se ha implementado validación fiscal completa. No imponer unicidad a expedientes, NSS o RFC sin decidir previamente su regla empresarial.

## 3. Catálogos y geografía

Base `areas`: `areas_trabajo` (PK id), `copes` (PK id y FK área), `empresa_areas` (PK empresa_id, area_id) y `empresa_copes` (PK empresa_id, cope_id; FK compuesta a empresa_areas y a área/COPE). Los IDs de área deben coincidir con `Personal.areas`. No usar el antiguo catálogo fijo del menú para interpretar estos IDs.

| Área (ID) | COPE (ID) | TEICO (1) | LECE (2) |
|---|---|---|---|
| Oaxaca (1) | CT PEC (1) | Sí | Sí |
| Oaxaca (1) | CT BDH (2) | Sí | Sí |
| Veracruz (2) | CT SAX (3) | No | Sí |
| Veracruz (2) | CT ALT (4) | No | Sí |
| Puebla (3) | CT TEH (5) | Sí | No |

Resultado esperado de catálogos iniciales: 3 áreas, 5 COPE, 4 relaciones empresa-área y 7 relaciones empresa-COPE. La geografía se comparte por autorización, no mediante duplicación de COPE.

| Categoría | Puestos (ID) |
|---|---|
| Operativo | Técnico (1), Ayudante técnico (2) |
| Administrativo | Supervisor Operativo (3), Supervisor Administrativo (4), Coordinador (5), Almacenista (6) |
| Directivo | Gerente (7), Director (8), Director General (9) |

Los nueve puestos están autorizados inicialmente en las dos empresas (18 relaciones); un Técnico puede trabajar en cobre, fibra óptica o montaje. Puesto y rol no son equivalentes.

## 4. Almacén (15 tablas; diseño previo)

| Grupo | Tablas y propósito |
|---|---|
| Ubicación | `almacenes_fisicos`, `empresa_almacenes`: ubicación física compartida con autorización por empresa |
| Catálogo | `articulos_estandar`, `catalogo`: AX, catálogo y códigos de barras compartidos |
| Existencia | `almacen`, `ont`, `modem`: materiales y equipos de la empresa en almacén |
| En campo | `miselaneo_en_campo`, `"ONT en Campo"`, `modem_en_campo` |
| Traslado | `movimientos`, `movimientos_materiales`, `ont_en_traslado`, `modem_en_traslado` |
| Entrega | `entregas`: registro de entrega; contrato a revisar |

Un COPE puede contener varios almacenes físicos; compartir infraestructura no equivale a compartir inventario. Se conoce la FK compuesta (empresa_id, almacen_id) hacia `empresa_almacenes` en existencia y la PK compuesta (empresa_id, número de serie) en ONT y módem. El catálogo AX es común; un número de serie puede repetirse entre empresas. No se autoriza transferir propiedad entre empresas por el simple hecho de mover materiales. La cantidad de existencia no puede ser negativa. Las relaciones restantes y el DDL exacto de las tablas de campo, movimientos y entregas deben obtenerse antes de adaptar el router.

## 5. Producción (4 tablas; diseño previo)

`a4_incentivos`, `cobre`, `fibra_optica`, `quejas`. Se reportaron 22 columnas por tabla, con `id` y `empresa_id` obligatorios. Se conocen folio PISA, teléfono, tarea, metraje, serie, modelo, imagen, expediente técnico, área, COPE, consumo JSONB, estatus y fechas de cuadre/posteo. No se impone unicidad por folio, teléfono, serie ni imagen: pueden aparecer en trabajos distintos. Las columnas y relaciones completas deben verificarse mediante exportación del esquema.

## 6. Política de migración e integridad

Las nuevas bases no reciben una importación masiva histórica. Los catálogos geográficos se recuperaron del diseño anterior; se previó registrar personal desde cero y mantener las bases antiguas para consumir existencias existentes. Debe precisarse el procedimiento de transición de consumos antes de activar Producción.

Migración de sesiones ya aplicada: `usuarios.session_version` y `usuario_empresas.session_version`, ambos BIGINT NOT NULL DEFAULT 1 con CHECK >= 1. Los roles de ambas tablas se ampliaron a VARCHAR(50). NSS y RFC conservan NOT NULL. No ejecutar nuevamente migraciones sin verificar el esquema y su historial.

Pendientes 30.30.5: exportar esquema y restricciones de las cuatro bases; comprobar coincidencia de catálogos interbase, referencias huérfanas, áreas/COPE, duplicados de vínculos, estados nulos e integridad de inventarios. Revisar si conviene añadir restricciones únicas parciales y endurecer `usuarios.estado`. Estos cambios requieren revisar datos y reglas, no aplicar DDL por suposición.

**Fuentes:** diseño y consultas pgAdmin compartidos; `database_Manager.py`, routers `personal.py` y `users.py`. Este documento no es un volcado SQL ni acredita un esquema completo actualizado.
