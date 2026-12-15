
import os
import logging
import psycopg2

from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv
from contextlib import contextmanager
from fastapi import HTTPException, status


# Cargar variables de entorno
load_dotenv()

logger = logging.getLogger(__name__)


class DatabaseManager:

    # Nombres lógicos utilizados por los routers
    _db_configs = {
        "Personal": "DB_PERSONAL_URL",
        "Áreas": "DB_AREAS_URL",
        "Almacen_construcción": "DB_ALMACEN_URL",
        "Producción": "DB_PRODUCCION_URL",
    }

    def __init__(self, db_name: str):
        self.db_name = db_name
        self.connection = None

    def connect(self):
        """Establece la conexión a PostgreSQL."""

        if self.connection and not self.connection.closed:
            return

        env_variable = self._db_configs.get(self.db_name)

        if not env_variable:
            logger.error(
                "Base de datos no configurada: %s",
                self.db_name
            )

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Base de datos no configurada"
            )

        dsn = os.getenv(env_variable)

        if not dsn:
            logger.error(
                "Variable de entorno faltante: %s",
                env_variable
            )

            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Conexión a base de datos no disponible"
            )

        try:
            self.connection = psycopg2.connect(
                dsn,
                connect_timeout=10,
                application_name=f"LECE-APP | {self.db_name}"
            )

        except psycopg2.Error:
            logger.exception(
                "Error conectando a %s",
                self.db_name
            )

            self.close()

            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="No fue posible conectar a la base de datos"
            )

    def _rollback(self):
        """Revierte una transacción de forma segura."""

        if self.connection and not self.connection.closed:
            try:
                self.connection.rollback()

            except psycopg2.Error:
                logger.exception(
                    "Error durante rollback en %s",
                    self.db_name
                )

                self.close()

    @contextmanager
    def get_cursor(self, db_name=None):
        """Administra el cursor y la transacción."""

        # Mantener compatibilidad con los routers actuales
        if db_name is not None and db_name != self.db_name:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Configuración de base de datos incompatible"
            )

        try:
            self.connect()

            with self.connection.cursor(
                cursor_factory=RealDictCursor
            ) as cursor:

                yield cursor

            self.connection.commit()

        except HTTPException:
            self._rollback()
            raise

        except psycopg2.IntegrityError:
            self._rollback()

            logger.exception(
                "Error de integridad en %s",
                self.db_name
            )

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="La operación incumple una restricción de datos"
            )

        except psycopg2.Error:
            self._rollback()

            logger.exception(
                "Error de PostgreSQL en %s",
                self.db_name
            )

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error al ejecutar la operación"
            )

        except Exception:
            self._rollback()
            raise

    def get_user(self, username: str):
        """Obtiene un usuario por su nombre de usuario."""

        with self.get_cursor("Personal") as cursor:
            cursor.execute(
                """
                SELECT *
                FROM usuarios
                WHERE usuario = %s
                """,
                (username,)
            )

            return cursor.fetchone()

    def execute_query(self, query, params=(), fetch=True):
        """Ejecuta una consulta SQL."""

        with self.get_cursor() as cursor:

            cursor.execute(query, params)

            if fetch and cursor.description is not None:
                return cursor.fetchall()

            return None

    def execute_many(self, query, params_list):
        """Ejecuta múltiples operaciones en una transacción."""

        with self.get_cursor() as cursor:
            cursor.executemany(query, params_list)

    def is_connected(self):
        """Comprueba el estado local de la conexión."""

        return bool(
            self.connection and not self.connection.closed
        )

    def check_connection(self):
        """Verifica la comunicación real con PostgreSQL."""

        with self.get_cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    current_database() AS database,
                    current_schema() AS schema,
                    1 AS connection_test
                """
            )

            return cursor.fetchone()

    def close(self):
        """Cierra la conexión de forma segura."""

        try:
            if self.connection and not self.connection.closed:
                self.connection.close()

        except psycopg2.Error:
            logger.exception(
                "Error cerrando conexión a %s",
                self.db_name
            )

        finally:
            self.connection = None

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_value, traceback):

        if exc_type is not None:
            self._rollback()

        self.close()

        return False
