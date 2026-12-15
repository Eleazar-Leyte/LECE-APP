-- LECE-APP
-- Base de datos: Personal
-- Referencia: 30.30.3.A
-- Ampliacion de longitud de roles.
-- Migracion previamente aplicada en Railway.

BEGIN;

ALTER TABLE public.usuarios
    ALTER COLUMN rol TYPE VARCHAR(50);

ALTER TABLE public.usuario_empresas
    ALTER COLUMN rol TYPE VARCHAR(50);

COMMIT;
