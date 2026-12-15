# 06. Instalación, operación y despliegue

## 1. Entorno local de desarrollo

Requisitos: Python y entorno virtual compatibles con las dependencias del repositorio, Git, PostgreSQL accesible (Railway o entorno de pruebas), VS Code y PowerShell en Windows. Para Desktop, dependencias PyQt6 y cliente HTTP; para Mobile, Flutter SDK y herramientas Android. No se fijan versiones exactas no verificadas contra los archivos de dependencias actuales.

Desde la raíz de `Nueva_APP`, si el entorno virtual `venv` ya existe:

```powershell
.\venv\Scripts\Activate.ps1
cd backend/API
python -m unittest discover -s tests -v
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

Ejecutar comandos uno por uno. Si falta una dependencia, instalar desde el `requirements.txt` vigente del backend; confirmar su ubicación antes de usar `pip install -r requirements.txt`. Dependencias conocidas: FastAPI, uvicorn, python-dotenv, python-jose, bcrypt, psycopg2, Pydantic v2, python-multipart para formulario OAuth2, httpx para pruebas. Contrastar el archivo real antes del despliegue. Si el servidor ya está activo, no iniciar otro en el mismo puerto.

## 2. Variables y secretos

| Variable | Uso |
|---|---|
| DB_PERSONAL_URL, DB_AREAS_URL | Conexión de Personal y áreas |
| DB_ALMACEN_URL, DB_PRODUCCION_URL | Conexión de almacén y producción |
| SECRET | Clave de firma JWT secreta, mínimo 32 bytes |
| ALGORITHM | HS256 |
| ACCESS_TOKEN_DURATION | Minutos; defecto del código 60 |
| SELECTION_TOKEN_DURATION | Minutos; defecto del código 5 |
| PORT | Puerto proporcionado/configurado en Railway |

En local, `load_dotenv()` carga las variables del entorno y del archivo `.env` disponible. Para acceder desde fuera de Railway, usar el proxy TCP público autorizado de cada base; para la API en el mismo proyecto, preferir la red privada. No publicar DSN completos. Las apps deben consumir una URL base de API centralizada por entorno, no las variables de conexión SQL. No usar localhost para apuntar desde un dispositivo físico al equipo de desarrollo.

## 3. Comprobación operativa

Desde otra terminal PowerShell:

```powershell
$baseUrl = 'http://127.0.0.1:8000'
Invoke-RestMethod -Uri "$baseUrl/health" -Method Get
Invoke-RestMethod -Uri "$baseUrl/health/db" -Method Get
```

Health 200 confirma respuesta de servicio; Health/db 200 confirma comunicación con las cuatro bases y coincidencia de nombre. No valida todo el esquema ni todas las operaciones. Si devuelve 503, comprobar configuración/servicios, sin copiar secretos al chat ni al registro. Swagger: abrir `http://127.0.0.1:8000/docs`.

## 4. Railway y control de cambios

Configuración de referencia ya utilizada: servicio API con raíz `backend/API`, Railpack y comando de inicio:

```text
python -m uvicorn main:app --host 0.0.0.0 --port $PORT
```

No usar `--reload` en producción. Los cuatro servicios PostgreSQL se encuentran en el mismo proyecto de Railway según la configuración anterior. Revisar variables, puerto y red privada. La base local de desarrollo se ha conectado a esas bases; por ello las pruebas mutantes deben limitarse a registros ficticios. Conviene separar staging de producción antes de operación real.

### Checklist de liberación (pendiente)

- Revisar `git status`, `git diff` y `git diff --cached`; verificar `.gitignore` y ausencia de `.env`, credenciales, JWT y datos personales. No agregar indiscriminadamente todos los archivos.
- Guardar el esquema y respaldo verificado de cada base antes de migrar; registrar SQL de roles y session_version con nombre, fecha, precondiciones y estrategia de reversión. No ejecutar de nuevo SQL ya aplicado sin verificarlo.
- Ejecutar los 16 casos existentes y las nuevas pruebas de módulo. Revisar el contrato OpenAPI y clientes.
- Registrar commit, versión y aprobación. Subir al repositorio y desplegar la revisión correcta. Confirmar que no queden instancias antiguas de la API que ignoren contadores de sesión.
- Verificar `/health`, `/health/db`, login y una operación crítica en Railway. Informar que los tokens legados exigirán nuevo login. Desactivar cuentas ficticias innecesarias.
- Si falla el despliegue, restaurar una revisión compatible con el esquema y la seguridad. No disminuir `session_version` ni recuperar tokens revocados; revisar la recuperación con backup y control de acceso.

Los procedimientos definitivos de respaldo/recuperación y publicación de instaladores Desktop/APK deben completarse con la configuración efectiva de los entornos. No se ha ejecutado un despliegue ni una restauración al generar esta documentación.

## 5. Diagnóstico rápido

| Síntoma | Acción |
|---|---|
| 401 | Login nuevo; verificar expiración o revocación; no compartir JWT |
| 403 | Revisar empresa, área, rol, estado de membresía y estado laboral |
| 422 | Corregir campos indicados por `detail`; no registrar el cuerpo |
| 503 | Verificar conectividad, variables y disponibilidad de servicios |
| Texto `TÃ©cnico` en PowerShell | Decodificar bytes de respuesta como UTF-8; no modificar datos correctos por una visualización incorrecta |

En PowerShell, las respuestas UTF-8 pueden comprobarse con `Invoke-WebRequest -UseBasicParsing` y `[System.Text.Encoding]::UTF8.GetString($response.RawContentStream.ToArray())`. Para contraseñas, solicitar con `Read-Host -AsSecureString`, convertir solo al enviar y borrar variables temporales en `finally`.
