
import logging

from fastapi import FastAPI, HTTPException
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
