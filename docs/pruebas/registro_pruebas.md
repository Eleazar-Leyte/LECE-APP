# 05. Registro de pruebas y aceptación

**Corte:** 14/12/2026. Las pruebas consignadas son evidencia compartida por el usuario. No se han ejecutado de nuevo contra sus servicios para preparar este documento.

## 1. Última ejecución automatizada

Comando desde `backend/API`, entorno virtual activo:

```powershell
python -m unittest discover -s tests -v
```

Resultado compartido: `Ran 16 tests in 1.357s`, `OK`. Posteriormente Uvicorn mostró `Application startup complete.` en `127.0.0.1:8000`. Esto acredita ejecución satisfactoria y arranque, no un despliegue de Railway ni una prueba integral de todos los módulos.

| ID | Caso automatizado | Resultado |
|---|---|---|
| JWT-01 | Revocación de empresa aislada | OK |
| JWT-02 | Reset global bloquea acceso y selección | OK |
| JWT-03 | Rechazo de JWT legado, expirado e inconsistente | OK |
| JWT-04 | Nueva membresía exige login | OK |
| JWT-05 | Identidad inactiva o sin autorización | OK |
| JWT-06 | NSS/RFC requeridos y rutas presentes | OK |
| JWT-07 | SQL de baja laboral acotado y solo en baja efectiva | OK |
| JWT-08 | Contrato público y empresa única | OK |
| JWT-09 | ID de membresía recreada invalida JWT | OK |
| JWT-10 | Cambio de empresa preserva captura | OK |
| JWT-11 | Mutaciones de usuario incrementan versión en el SQL | OK |
| VAL-01 | Clave arbitraria de diccionario protegida | OK |
| VAL-02 | Handler registrado, Health y otros HTTP intactos | OK |
| VAL-03 | JSON malformado | OK |
| VAL-04 | Campo obligatorio e índice de lote | OK |
| VAL-05 | Entrada sensible y mensaje personalizado | OK |

Archivos: `tests/test_session_versions.py` (11 casos) y `tests/test_validation_errors.py` (5 casos). Usan FastAPI/TestClient y dependencias simuladas en las operaciones de base de datos. No acreditan por sí solos restricciones SQL reales, concurrencia, despliegue ni comportamiento visual de clientes.

## 2. Integración registrada

| Caso | Evidencia / resultado | Estado |
|---|---|---|
| Infraestructura | Cuatro conexiones PostgreSQL válidas y Health 200 reportados previamente | Validado previamente |
| Personal y catálogos | Altas, modificación, baja/reactivación, importación con rollback y permisos por empresa/área | Validado previamente |
| Gestión de usuarios | Creación, asignación de empresa, permisos globales y empresariales | Validado previamente |
| 30.30.1 territorio | Consulta y mutaciones fuera de área rechazadas, registro conservado | Validado |
| 30.30.2 UTF-8 | Rol exacto Personal Técnico al decodificar explícitamente UTF-8; mojibake de PowerShell no implica corrupción SQL | Validado |
| G.1 reset de cuenta | Antiguo JWT 401 en login/me y Personal; nueva sesión válida | Validado |
| G.2 baja global | 401 durante baja y después de reactivar; nueva sesión válida; contador final 4 del usuario 3 | Validado |
| G.3 reset multiempresa | Tokens TEICO, LECE y selección rechazados con 401; cambio bloqueado; nuevas sesiones válidas | Funcional validado; incremento adicional no explicado |
| H.1 revocación empresarial | TEICO 403 en baja, 401 al reactivar; LECE válida; cambio a TEICO con JWT anterior rechazado; contador 4/1 | Validado |
| H.2 baja administrativa | Contador de membresía 1→2, estado laboral false→true; JWT anterior 401; nuevo login y consulta de 3 registros | Funcional validado; no se aportó evidencia separada de baja repetida ni de cada solicitud durante baja |
| H.3 baja operativa | Login técnico válido, consulta de 3 registros, 0 con NSS/RFC/dirección expuestos; contador seguía en 1 y faltaba token anterior | Parcial; prueba de baja DELETE/PATCH y revocación real pendiente |
| 30.30.4 errores | 5 pruebas nuevas aprobadas; las 11 anteriores continúan OK | Validado automatizado y arranque local |

La revocación laboral operativa comparte función con la administrativa y tiene cobertura automatizada. Se acordó aplazar la última comprobación de integración, no declararla completada. No volver a ejecutar la batería manual completa durante el desarrollo ordinario.

## 3. Incidencias y observaciones abiertas

- En G.3 el contador global de la cuenta ficticia ID 2 terminó en 3 frente al 2 previsto a partir de la referencia anterior. Se desconoce si hubo un reset adicional; no reducir el contador ni corregirlo por suposición.
- El último intento de validar la sesión `admin_global` antes de H.3 devolvió credenciales inválidas. Es compatible con expiración, pero la causa exacta no se verificó.
- La cuenta ficticia ID 2 tiene una segunda membresía (ID 6) agregada para pruebas. Ambas estaban activas al último estado confirmado. Los datos de prueba se conservan temporalmente; desactivar al dejar de necesitarlos y limpiar con autorización.

## 4. Últimas versiones de sesión confirmadas

| Usuario ID | Empresa | Global | Empresarial | Estado de membresía |
|---|---|---:|---:|---|
| 1 | TEICO | 1 | 1 | Activa |
| 1 | LECE | 1 | 1 | Activa |
| 2 (prueba) | TEICO | 3 | 4 | Activa |
| 2 (prueba) | LECE | 3 | 1 | Activa |
| 3 (prueba) | TEICO | 4 | 2 | Activa; laboral activo |
| 4 (prueba) | TEICO | 1 | 1 | Activa; laboral activo |

Son resultados históricos compartidos, no consulta en tiempo real. No incluir hashes, tokens o contraseñas en el registro.

## 5. Criterios de cierre por módulo

Ejecutar las pruebas automatizadas existentes y añadir casos para cambios nuevos. Hacer pruebas manuales solo de flujos críticos reales y de interfaz. Antes de la liberación: revisar regresión de rutas, permisos, datos interempresa, H.3, despliegue Railway, integración Desktop/Mobile y escenarios de inventario. Confirmar revocación en todas las instancias, comportamiento de sesión vencida y manejo 422 desde clientes. No publicar como versión estable mientras haya fallos críticos o falta de validación de seguridad relevante.
