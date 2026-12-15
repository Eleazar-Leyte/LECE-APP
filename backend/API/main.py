
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from db.database_Manager import DatabaseManager

from routers import (
    auth,
    users,
    personal,
    almacen,
    produccion,
    montaje,
    reportes
)


logger = logging.getLogger(__name__)


app = FastAPI(
    title="LECE-APP API",
    description="Sistema de gestión empresarial multiempresa",
    version="2.0.0"
)


# ==========================================
# ERRORES DE VALIDACIÓN SIN DATOS SENSIBLES
# ==========================================

# Mensajes fijos: nunca devolver error["msg"] directamente, ya que un
# validador personalizado puede incluir el valor recibido.
_VALIDATION_MESSAGES = {
    "missing": "Campo obligatorio.",
    "string_type": "Se esperaba un texto.",
    "string_too_short": "El texto es demasiado corto.",
    "string_too_long": "El texto es demasiado largo.",
    "int_type": "Se esperaba un número entero.",
    "int_parsing": "Se esperaba un número entero.",
    "float_type": "Se esperaba un número.",
    "float_parsing": "Se esperaba un número.",
    "bool_type": "Se esperaba un valor booleano.",
    "bool_parsing": "Se esperaba un valor booleano.",
    "greater_than": "El valor debe ser mayor que el mínimo permitido.",
    "greater_than_equal": "El valor es inferior al mínimo permitido.",
    "less_than": "El valor debe ser menor que el máximo permitido.",
    "less_than_equal": "El valor supera el máximo permitido.",
    "literal_error": "El valor no pertenece a las opciones permitidas.",
    "enum": "El valor no pertenece a las opciones permitidas.",
    "list_type": "Se esperaba una lista.",
    "dict_type": "Se esperaba un objeto.",
    "model_type": "Se esperaba un objeto.",
    "model_attributes_type": "Se esperaba un objeto.",
    "json_invalid": "El JSON de la solicitud no es válido.",
    "json_type": "Se esperaba un valor JSON válido.",
    "string_pattern_mismatch": "El texto no tiene el formato requerido.",
    "date_type": "Se esperaba una fecha.",
    "date_parsing": "La fecha no es válida.",
    "date_from_datetime_parsing": "La fecha no es válida.",
    "datetime_parsing": "La fecha y hora no son válidas.",
    "extra_forbidden": "El campo no está permitido.",
    "value_error": "Valor no válido.",
    "assertion_error": "Valor no válido.",
}

# Los campos declarados en los módulos actuales pueden identificarse
# sin reproducir claves arbitrarias enviadas por el cliente.
# Ampliar esta lista al incorporar nuevos campos públicos de la API.
_PUBLIC_VALIDATION_FIELDS = frozenset({
    "body", "query", "path", "header", "cookie",
    "username", "password", "grant_type", "scope", "client_id",
    "client_secret", "nueva_password", "usuario", "nombre",
    "empresa_id", "id", "id_usuario", "usuario_id", "membresia_id",
    "id_area", "area_id", "area", "id_puesto", "puesto",
    "id_personal", "id_personal_admin", "id_personal_operativo",
    "rol", "estado", "tipo", "cope", "incluir_inactivos",
    "apellido_paterno", "apellido_materno", "correo", "telefono",
    "extension", "direccion", "nss", "rfc",
    "expediente_tecnico_cobre", "expediente_tecnico_fo",
    "cantidad", "unidad", "descripcion", "numero_serie",
    "codigo_ax", "codigo_barras", "codigo_catalogo", "modelo",
    "almacen_id", "id_almacen", "id_movimiento", "proyecto",
    "folio_pisa", "telefono_asignado", "tipo_tarea", "cantidad_mts",
    "modelo_modem", "modelo_ont", "imagen", "exp_tecnico",
    "consumo", "estatus", "fecha_cuadre", "fecha_posteo",
    "fecha_inicio", "fecha_fin",
})


def _safe_validation_location(location, body):
    safe_location = []
    # Solo se utilizan índices reales de listas; nunca claves arbitrarias
    # de diccionarios ni valores del cuerpo como texto de respuesta.
    node = body if location and location[0] == "body" else None

    for position, part in enumerate(location):
        if isinstance(part, str) and part in _PUBLIC_VALIDATION_FIELDS:
            safe_location.append(part)
        elif (
            type(part) is int
            and isinstance(node, list)
            and 0 <= part < len(node)
        ):
            safe_location.append(part)
        else:
            safe_location.append("<campo>")

        if position == 0:
            continue
        if isinstance(node, dict) and isinstance(part, (str, int)):
            node = node.get(part)
        elif (
            isinstance(node, list)
            and type(part) is int
            and 0 <= part < len(node)
        ):
            node = node[part]
        else:
            node = None

    return safe_location


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):
    details = []

    for error in exc.errors():
        error_type = error.get("type", "validation_error")
        location = _safe_validation_location(
            error.get("loc", ()), exc.body
        )

        message = _VALIDATION_MESSAGES.get(error_type, "Valor no válido.")
        if error_type not in _VALIDATION_MESSAGES:
            error_type = "validation_error"

        if (
            error_type == "value_error"
            and location
            and location[-1] in ("password", "nueva_password")
        ):
            message = (
                "La contraseña debe contener al menos 8 caracteres "
                "y no superar 72 bytes UTF-8."
            )

        details.append({
            "loc": location,
            "msg": message,
            "type": error_type
        })

    # No serializar exc.body, input, ctx, url ni la excepción completa.
    return JSONResponse(status_code=422, content={"detail": details})


# ==========================================
# ROUTERS
# ==========================================

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(personal.router)
app.include_router(almacen.router)
app.include_router(produccion.router)
app.include_router(montaje.router)
app.include_router(reportes.router)


# ==========================================
# ESTADO GENERAL DE LA API
# ==========================================

@app.get("/health", tags=["Health"])
def health_check():

    return {
        "status": "ok",
        "service": "LECE-APP API"
    }


# ==========================================
# VERIFICACIÓN DE BASES DE DATOS
# ==========================================

@app.get("/health/db", tags=["Health"])
def database_health_check():

    databases = {
        "personal": ("Personal", "Personal"),
        "areas": ("Áreas", "areas"),
        "almacen": (
            "Almacen_construcción",
            "almacen_construccion"
        ),
        "produccion": ("Producción", "produccion")
    }

    results = {}
    all_connected = True

    for key, config in databases.items():

        logical_name, expected_database = config

        db = DatabaseManager(logical_name)

        try:
            result = db.check_connection()

            if result["database"] != expected_database:

                all_connected = False

                logger.error(
                    "Base incorrecta para %s. "
                    "Esperada: %s. Actual: %s",
                    logical_name,
                    expected_database,
                    result["database"]
                )

                results[key] = {
                    "status": "error",
                    "connected": True,
                    "database_valid": False
                }

            else:

                results[key] = {
                    "status": "ok",
                    "connected": True,
                    "database_valid": True
                }

        except HTTPException:

            all_connected = False

            results[key] = {
                "status": "error",
                "connected": False
            }

        except Exception:

            all_connected = False

            logger.exception(
                "Error verificando %s",
                logical_name
            )

            results[key] = {
                "status": "error",
                "connected": False
            }

        finally:
            db.close()

    return JSONResponse(
        status_code=200 if all_connected else 503,
        content={
            "status": "ok" if all_connected else "degraded",
            "databases": results
        }
    )
