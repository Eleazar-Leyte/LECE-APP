# 01. Arquitectura técnica

## 1. Objetivo y alcance

LECE-APP es un ERP multiempresa orientado a la gestión de personal, materiales, producción y montaje. Las dos empresas iniciales son TEICO (ID 1) y LECE Comunicaciones (ID 2). Comparten catálogos y ubicaciones físicas cuando existe autorización, pero sus registros y operaciones deben permanecer segregados. La administración global exige autorización explícita; no es un privilegio implícito del rol Admin.

## 2. Componentes

```mermaid
flowchart TD
    D[Desktop · PyQt6] -->|HTTPS / JSON / Bearer| A[FastAPI · Railway]
    M[Mobile · Flutter Android] -->|HTTPS / JSON / Bearer| A
    A --> S[Autenticación y autorización]
    A --> B[DatabaseManager · psycopg2]
    B --> P[(Personal)]
    B --> G[(areas)]
    B --> W[(almacen_construccion)]
    B --> R[(produccion)]
```

El cliente no debe conectarse directamente a PostgreSQL ni decidir la empresa de una operación protegida mediante datos arbitrarios. El backend deriva el contexto de la identidad autenticada. En Desktop se utiliza PyQt6; en Mobile, Flutter/Dart y almacenamiento seguro para credenciales de sesión. FastAPI/Pydantic valida solicitudes, python-jose firma/verifica JWT y bcrypt protege las contraseñas. PostgreSQL se administra con psycopg2. Git/GitHub conserva las versiones; Railway aloja la API y cuatro servicios PostgreSQL.

## 3. Organización conocida del repositorio

```text
Nueva_APP/
  backend/API/
    main.py
    routers/
      auth.py, users.py, personal.py
      almacen.py, produccion.py, montaje.py, reportes.py
    db/
      database_Manager.py
      models/user.py
    tests/
      test_session_versions.py
      test_validation_errors.py
  desktop/
    modules/                 # Controladores e interfaces PyQt6
  mobile/                    # Proyecto Flutter
  docs/                      # Esta documentación, propuesta
```

No se ha revisado el árbol completo actual. Los siete routers se incluyen en `main.py`; el registro de un router no acredita su adaptación multiempresa.

## 4. Estado de componentes

| Componente | Estado al corte |
|---|---|
| Railway, cuatro bases PostgreSQL | Conexión validada anteriormente; verificar tras desplegar |
| Auth, Users, Personal | Implementados y probados en backend local con DB Railway |
| Catálogos de empresas, puestos y geografía | Cargados; reglas de ámbito probadas |
| Desktop | Login y menú existentes; adaptación a selección de empresa, roles y Personal pendiente |
| Flutter | Login conectado anteriormente; adaptación al contrato multiempresa y menú pendiente |
| Almacén | Tablas creadas; revisión del router/controladores y segregación pendiente |
| Producción | Tablas creadas; reglas de consumo y router por adaptar |
| Montaje, Reportes, Configuración | Revisar y desarrollar/adaptar según corresponda |
| Contabilidad, RH ampliado, chat interno | Alcance futuro, no entregado |

## 5. Matriz de permisos

La matriz combina lo confirmado en Auth/Users/Personal con el menú Desktop existente. Los permisos de los módulos no revisados son intención de navegación, no garantía de autorización en servidor.

| Operación | Admin | Personal Administrativo | Personal Técnico |
|---|---|---|---|
| Consultar catálogos de área/COPE y personal operativo | Empresa activa | Área asignada | Área asignada; datos mínimos |
| Gestionar personal operativo | Sí | Área asignada | No |
| Gestionar personal administrativo y directivo | Sí | No | No |
| Gestión de usuarios empresarial | Sí, con restricciones | No | No |
| Administración global | Solo con `es_admin_global` | No en roles previstos | No |
| Almacén / Producción / Montaje (menú) | Sí | No | Sí |
| Reportes (menú) | Sí | Sí | No |
| Configuración (menú) | Sí | No | No |

El puesto laboral (por ejemplo, Gerente o Supervisor Operativo) no determina el rol de acceso. Los permisos futuros de Gerentes no se han definido. La consulta mínima del técnico es una dependencia funcional para Almacén, Producción y Montaje, no acceso al módulo de gestión de personal.

## 6. Reglas para incorporar un módulo

1. Definir entidades, empresa propietaria, ubicación, permisos y transiciones de estado.
2. Revisar el DDL real, restricciones y compatibilidad de datos. Usar transacciones para operaciones relacionadas; no asumir transacciones distribuidas entre bases.
3. Proteger cada endpoint con las dependencias de autenticación y autorización; derivar empresa del token y validar área/COPE/almacén según corresponda.
4. Adaptar Desktop/Mobile al contrato, sin exponer secretos ni usar identificadores de otra empresa. Al cambiar de empresa, limpiar datos, filtros, selecciones y solicitudes anteriores en curso.
5. Añadir pruebas automatizadas de éxito, límites, aislamiento y una comprobación de integración crítica. Actualizar documentación y registrar pendientes antes de pasar al siguiente módulo.

**Referencia:** `main.py`, `database_Manager.py`, routers Auth/Users/Personal y `menu_admin.py`; decisiones de arquitectura registradas durante el desarrollo.
