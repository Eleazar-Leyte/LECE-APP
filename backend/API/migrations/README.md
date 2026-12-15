# Migraciones PostgreSQL - LECE-APP

## Bases de datos
- Personal
- areas
- almacen_construccion
- produccion

## Migraciones registradas

| Archivo | Estado |
|---|---|
| personal/000_role_length.sql | Aplicada |
| personal/001_session_versions.sql | Aplicada |

## Reglas

- Realizar respaldos antes de aplicar migraciones.
- Ejecutar cada migracion en su base correspondiente.
- No repetir migraciones previamente aplicadas.
- No almacenar credenciales ni datos personales.
- Registrar los cambios estructurales en Git.

## Alcance

El esquema inicial completo queda pendiente de incorporar.
