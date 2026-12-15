# Historial de desarrollo y decisiones

## Línea base documental 0.1 — 14/12/2026

| Referencia | Cambio / decisión | Estado |
|---|---|---|
| ARQ-001 | PostgreSQL y FastAPI centralizados en Railway, PyQt6 y Flutter como clientes | Infraestructura validada anteriormente |
| ARQ-002 | Dos empresas, identidad global y membresía; administración global explícita | Implementado en Auth/Users/Personal |
| DAT-001 | Catálogos de puestos y geografía con autorización por empresa | Cargados y probados |
| DAT-002 | NSS/RFC obligatorios; puesto laboral separado de rol | Implementado |
| SEG-001 / 30.30.1 | Aislamiento territorial y protección de campos técnicos | Validado |
| 30.30.2 | Diagnóstico de codificación UTF-8 en PowerShell | Validado |
| SEG-002 / 30.30.3 | Versiones de sesión global/empresarial y baja laboral | Implementado; integración H.3 pendiente |
| SEG-003 / 30.30.4 | Sanitización global de RequestValidationError | 16/16 pruebas, arranque local correcto |
| 30.30.5 | Integridad PostgreSQL | Siguiente |
| 30.30.6 | Limpieza ficticios | Pospuesta con autorización posterior |
| 30.30.7 | Registro de migraciones y cambios en Git | Pendiente |
| 30.30.8 | Despliegue y validación Railway | Pendiente |

## Próximos entregables

- Personal y Usuarios: adaptar login/selección empresarial, menú, catálogos dinámicos, formularios, edición, bajas e importación Desktop. El menú previo contiene un mapa fijo de áreas incompatible con los IDs geográficos actuales; usar `area_name` y catálogo autorizado. Evitar acceso directo a `usuario_actual["area"]` cuando el campo pueda faltar. Tratar 401/403/422 y timeouts. Confirmar consistencia de la empresa y del token al cambiar de contexto.
- Almacén: obtener DDL y routers/controladores vigentes; diseñar operaciones atómicas por empresa y almacén, validar series y existencias, revisar inventario anterior y consumos.
- Producción, Montaje, Reportes y Configuración: revisar contratos, permisos e integración de acuerdo con el avance de Almacén. Integrar progresivamente Mobile; no duplicar lógica de negocio de la API.
- Actualizar manual con capturas reales, completar aceptación y respaldos, y preparar publicación.

No se asignan fechas de entrega ni se declara terminado el ERP. Esta revisión no modifica código ni datos.
