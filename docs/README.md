# LECE-APP | Documentación del proyecto

**Revisión documental:** 0.1 · 14 de diciembre de 2026  
**API declarada:** 2.0.0 · **Estado:** línea base de desarrollo, no versión liberada.

## Alcance y navegación

Este paquete consolida la infraestructura, las decisiones multiempresa y los módulos de Autenticación, Usuarios y Personal. Se entrega en Markdown para versionarlo en GitHub y actualizarlo por módulo. No sustituye el código ni constituye certificación de seguridad o aceptación de producción.

| Documento | Contenido |
|---|---|
| [Arquitectura](arquitectura/arquitectura.md) | Componentes, alcance, roles y siguientes módulos |
| [Modelo de datos](bases_de_datos/modelo_datos.md) | Relaciones, catálogos y reglas de integridad |
| [Referencia API](api/referencia.md) | 38 operaciones documentadas, incluido Health |
| [Seguridad](seguridad/seguridad.md) | JWT, autorizaciones, privacidad y riesgos pendientes |
| [Control de calidad](pruebas/registro_pruebas.md) | Evidencias, limitaciones y criterios de cierre |
| [Instalación y administración](despliegue/instalacion.md) | Entorno local, Railway, Git y operación |
| [Manual de usuario](manual_usuario/manual.md) | Guía funcional preliminar para roles y módulos |
| [Historial](CHANGELOG.md) | Hitos y decisiones de esta línea base |

## Fuentes y criterios de trazabilidad

- Código revisado: paquete `LECE_APP_revocacion_JWT.zip` (routers `auth.py`, `users.py`, `personal.py`, modelo `db/models/user.py` y `tests/test_session_versions.py`); `main.py` actualizado y `tests/test_validation_errors.py`; `database_Manager.py`; menú Desktop `menu_admin.py` y controladores/UI de Personal compartidos previamente. Se toma como referencia el código actualizado que el usuario indica haber instalado, no una inspección del repositorio remoto.
- Evidencia de ejecución: consultas y resultados de pgAdmin4 y PowerShell compartidos durante las pruebas 30.30.1–30.30.4, incluido el último resultado de 16/16 y arranque de Uvicorn.
- Diseño de datos: esquemas y decisiones previamente compartidos. Para Almacén y Producción se registra el inventario conocido y no un DDL certificado; falta exportar y contrastar los esquemas completos.
- Se distingue entre **implementado**, **validado localmente**, **validación parcial** y **pendiente**. La API publicada en Railway no se considera actualizada por el éxito de la ejecución local.

## Mantenimiento

Actualizar estos documentos con cada cambio relevante: contrato API, migración, regla de negocio, permisos, interfaz, resultados de pruebas y limitaciones. No incluir contraseñas, JWT, DSN completos, datos fiscales ni datos personales reales. No copiar archivos de configuración secretos a Git.

**Siguiente trabajo:** 30.30.5, revisión condensada de integridad PostgreSQL; luego registro de migraciones y despliegue controlado, adaptación Desktop de Personal/Usuarios y revisión de Almacén. La limpieza definitiva de datos ficticios se pospone hasta que se autorice y no sean necesarios.
