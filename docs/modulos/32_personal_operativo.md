# Fase 32.1 — Personal operativo (Desktop)

## Alcance

Primer incremento funcional del módulo Personal. Reemplaza el controlador y la vista operativa; añade un cliente HTTP y validación independientes de Qt. Conserva la navegación de `MenuAdmin(usuario_actual)` y el contexto de sesión de fase 31. No modifica backend, migraciones, bases de datos ni otros módulos.

## Interfaz y experiencia

- Encabezado con empresa activa, rol y área; usa la paleta claro/oscuro del menú rediseñado (`inicio._theme`).
- Consulta por área y COPE, opción Incluir bajas, tabla de resultados de solo lectura, acciones de registro, edición/detalle, baja/reactivación y actualización de catálogos.
- Formulario lateral con puesto operativo, nombres, expedientes, área, COPE, NSS, RFC y dirección. Los campos obligatorios respetan el contrato actual; puesto, área y COPE provienen de catálogos autorizados. No se fija un ID de puesto.
- No se muestran NSS, RFC ni dirección en la tabla general. El usuario autorizado los consulta en el formulario de detalle. La exportación incluye los datos personales y requiere confirmación.
- Una operación en segundo plano a la vez, con estado visible. No se puede navegar o cerrar el módulo mientras haya un trabajador activo. No se reintentan automáticamente escrituras. Al guardar, se recarga la consulta de destino.
- Las áreas, puestos y COPE se cargan al entrar al módulo y se conservan en memoria de esa instancia. Cambiar filtros no hace consultas de catálogos; pulsar Consultar obtiene los registros. Actualizar catálogos vuelve a consultar el servidor. Esta estrategia es adecuada para el catálogo geográfico actual de pocas áreas.

## Contrato utilizado

| Método | Ruta | Uso |
|---|---|---|
| GET | `/personal/areas` | Áreas autorizadas |
| GET | `/personal/puestos?tipo=Operativo` | Puestos operativos |
| GET | `/personal/areas/{id}/copes` | COPE por área |
| GET | `/personal/?area_id=...&cope=...&incluir_inactivos=...` | Listado |
| GET | `/personal/operativo/{id}` | Detalle |
| POST | `/personal/` | Alta |
| PUT | `/personal/operativo/{id}` | Edición |
| PATCH | `/personal/operativo/{id}/estado` | Baja lógica / reactivación |
| POST | `/personal/importar-excel` | Alta por lote |

Se usa la URL validada y el JWT de acceso de la sesión; no se envía un `empresa_id` elegido por Desktop para escrituras. La API determina empresa y permisos. Admin y Personal Administrativo son los únicos roles habilitados para abrir la gestión operativa. Las consultas limitadas del personal técnico siguen siendo responsabilidad de los demás módulos y de la API.

El cliente descarta listados y detalles que no coincidan con el contexto empresarial. En HTTP 401 se retorna al Login si existe el propietario de sesión. En 403 se comprueba la sesión: un rechazo territorial no implica cerrar una sesión válida. La comprobación local de expiración cada 15 segundos es solo una ayuda de UX; FastAPI sigue siendo la autoridad. No se implementa revocación de tokens por cierre de sesión voluntario.

## Excel

Se usa `.xlsx` y openpyxl. Los antiguos `.xls` deben convertirse previamente. Descarga la plantilla nueva, con `id_puesto` e `id_area` explícitos. Los campos textuales (especialmente NSS, RFC y expedientes) se deben almacenar como texto para preservar ceros iniciales. No se aceptan fórmulas en celdas importadas. Se validan todas las filas antes de enviar el lote; el backend conserva su propia validación y transacción. Una importación agrega registros; no actualiza por ID. Las columnas adicionales como ID y estado se ignoran al importar. El archivo debe manejarse como información personal confidencial.

## Validación

Se ejecutaron 31 pruebas unitarias en el entorno de preparación: 21 de autenticación previas y 10 nuevas de Personal. Las nuevas cubren obligatorios, ceros iniciales, catálogos, alcance empresarial, métodos HTTP, manejo de errores, rechazo de fórmulas y archivos Excel. Todas pasaron. Sintaxis Python comprobada. No se ejecutó PyQt6 ni se hicieron operaciones contra Railway/PostgreSQL. Se requiere validar la interfaz, alta/edición/baja/reactivación e importación con datos ficticios en el entorno del usuario antes de producción.

## Próximos pasos

Completar personal administrativo y directivo, adaptar el menú y la documentación de usuario cuando esas categorías estén integradas; revisar manejo de datos sensibles, rendimiento con volúmenes grandes y pruebas reales. Los restantes módulos heredados no se consideran adaptados por este cambio.
