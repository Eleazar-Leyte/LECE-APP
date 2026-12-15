-- LECE-APP
-- Base de datos: Personal
-- Referencia: 30.30.3.C
-- Control de versiones de sesiones JWT.
-- Migracion previamente aplicada en Railway.
-- No ejecutar nuevamente sobre una base ya migrada.

BEGIN;

ALTER TABLE public.usuarios
    ADD COLUMN session_version BIGINT NOT NULL DEFAULT 1,
    ADD CONSTRAINT chk_usuarios_session_version
        CHECK (session_version >= 1);

ALTER TABLE public.usuario_empresas
    ADD COLUMN session_version BIGINT NOT NULL DEFAULT 1,
    ADD CONSTRAINT chk_usuario_empresas_session_version
        CHECK (session_version >= 1);

COMMIT;
