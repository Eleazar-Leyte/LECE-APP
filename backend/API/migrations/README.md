# Migraciones PostgreSQL - LECE-APP

Las migraciones se organizan por base de datos:

- personal: Personal
- areas: areas
- almacen: almacen_construccion
- produccion: produccion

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

Las migraciones actuales requieren las tablas previamente creadas.
El esquema inicial completo de las cuatro bases de datos
queda pendiente de incorporar.
