# 07. Manual de usuario — versión preliminar

**Estado:** guía funcional de referencia, no manual de una interfaz final certificada. La selección multiempresa y las operaciones se describen según el backend existente; los controles, botones y capturas se incorporarán cuando la adaptación Desktop y Mobile esté validada. No se presentan pantallas inventadas.

## 1. Iniciar y cerrar sesión

1. Abrir la aplicación y proporcionar el usuario y contraseña asignados. No compartir la contraseña.
2. Si se dispone de una empresa autorizada, el acceso se establece automáticamente. Si se dispone de varias, elegir TEICO o LECE Comunicaciones según la tarea. Esta selección está implementada en API; su integración en ambos clientes queda por completar.
3. Verificar la empresa activa, el rol y el área antes de registrar o consultar información. El menú muestra funciones según el rol; las autorizaciones finales dependen del servidor.
4. Al terminar, cerrar la sesión y no dejar el equipo abierto a terceros. Si aparece una indicación de sesión vencida o invalidada, iniciar sesión otra vez. No repetir la operación a ciegas si se desconoce si se guardó.

Para cambiar de empresa, utilizar la función correspondiente cuando esté disponible. No reutilizar datos ni filtros de la empresa anterior. Si se concedió una empresa nueva o se reactivó la autorización, iniciar sesión nuevamente.

## 2. Funciones según el perfil

| Perfil | Funciones previstas |
|---|---|
| Admin | Personal, Usuarios y demás funciones autorizadas por empresa |
| Personal Administrativo | Gestión de personal operativo de su área; Reportes según autorización del módulo |
| Personal Técnico | Consultas operativas mínimas y funciones de Almacén, Producción y Montaje conforme se adapten |
| Admin con autorización global | Gestión de identidades y asignación a empresas; operación dentro de la empresa activa |

No se obtiene permiso de administración por ser Gerente, Director o Supervisor. Solicitar al responsable de accesos cualquier modificación del rol.

## 3. Personal operativo

Procedimiento funcional (API disponible; formulario Desktop en adaptación):

1. Elegir área y COPE autorizados para consultar colaboradores.
2. Para un alta, seleccionar un puesto operativo autorizado e introducir apellido paterno, apellido materno, nombre, NSS y RFC. Agregar expedientes de cobre/fibra y dirección si procede.
3. Revisar datos y guardar. No usar NSS/RFC inventados en registros reales; los datos son obligatorios.
4. Para actualizar, seleccionar el colaborador y confirmar su empresa antes de modificarlo. Un colaborador con cuenta vinculada no puede cambiar de área sin coordinar primero su membresía.
5. Para una baja, confirmar que se trata del colaborador correcto. Es una baja lógica: conserva su registro e historial y afecta el acceso asociado. Reactivar solo con autorización; el usuario deberá iniciar sesión otra vez.

La importación desde Excel está soportada por el backend mediante una lista JSON. La interfaz deberá convertir el archivo, preservar ceros iniciales de identificadores y validar puestos, área, COPE, NSS y RFC. Si una fila incumple una regla, el lote se revierte; corregir el archivo completo antes de reintentar. El formato de plantilla definitivo queda pendiente de la integración Desktop.

## 4. Personal administrativo y directivo

El administrador puede gestionar los registros de la empresa activa. En personal administrativo se requieren nombre, apellidos, puesto, área y correo; teléfono, extensión y dirección son opcionales. Para un directivo, registrar nombre, apellido paterno, área y puesto descriptivo o de catálogo. Verificar que el registro pertenece a la empresa correcta al guardar o cambiar estado.

Las acciones de alta, detalle, actualización y baja/reactivación están disponibles en API. La interfaz final de directivos y las capturas de los procedimientos están pendientes.

## 5. Usuarios y contraseñas

El administrador crea cuentas de su empresa, selecciona rol, área y colaborador cuando sea requerido. Los técnicos y administrativos deben vincularse al tipo de personal correspondiente. No crear otra cuenta para una identidad existente sin revisar si debe asignarse una membresía; solo administración global asigna empresas adicionales.

Al restablecer una contraseña, establecer una clave de al menos 8 caracteres que no exceda 72 bytes UTF-8, preferiblemente larga y única. Para cuentas con múltiples empresas o rol Admin, acudir al administrador global. El restablecimiento invalida sesiones anteriores de todas las empresas. Si solo se desea impedir acceso a una empresa, desactivar esa membresía; si se desea impedir todo acceso, solicitar la desactivación global. No confundir baja laboral con desactivación de cuenta.

## 6. Funciones en desarrollo

Almacén (inventarios, entradas/salidas, entregas y traslados), Producción (registro de tareas y consumos), Montaje, Reportes y Configuración requieren completar y validar sus interfaces y contratos multiempresa. No utilizar esta guía como procedimiento operativo definitivo para dichos módulos. Sus capítulos se incorporarán conforme se termine cada integración.

## 7. Mensajes y solución de problemas

| Mensaje / situación | Qué hacer |
|---|---|
| Sesión invalidada | Volver a iniciar sesión con la contraseña actual |
| No tiene autorización | Revisar empresa seleccionada; solicitar acceso al responsable |
| Campo obligatorio / valor no válido | Revisar y completar el dato solicitado |
| Registro duplicado / conflicto | Consultar si el registro ya existe antes de crear otro |
| Servicio no disponible | Informar a soporte; no repetir altas si se desconoce su resultado |

Para reportar un problema, indicar módulo, empresa, acción realizada, mensaje y momento del incidente. No enviar contraseñas, JWT, NSS, RFC, domicilios ni capturas que revelen datos de terceros.

**Pendiente de publicación final:** capturas reales, pasos exactos de interfaz, plantilla Excel, versión Desktop/Android, y aprobación de usuarios por módulo.
