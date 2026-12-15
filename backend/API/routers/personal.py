"""Router Personal multiempresa. Requiere los catálogos empresariales activos.

Los campos NSS y RFC son obligatorios para el personal operativo.
Las categorías de puesto propuestas son Operativo, Administrativo y Directivo.
"""
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .auth import current_user, require_admin
from db.models.user import User
from db.database_Manager import DatabaseManager

router = APIRouter(prefix="/personal", tags=["personal"])

TipoPuesto = Literal["Operativo", "Administrativo", "Directivo"]
IdPositivo = Annotated[int, Field(gt=0)]
IdRuta = Annotated[int, Path(gt=0)]


class DatosBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("*", mode="before")
    @classmethod
    def vacio_opcional(cls, value, info):
        # No alterar nombres obligatorios ni identificadores.
        if info.field_name in {
            "expediente_tecnico_cobre", "expediente_tecnico_fo", "nss", "rfc",
            "direccion", "telefono", "extension", "correo", "puesto"
        } and isinstance(value, str) and not value.strip():
            if cls.model_fields[info.field_name].is_required():
                return value
            return None
        return value


class PersonalCreate(DatosBase):
    # Compatibilidad: nunca se utiliza para INSERT.
    id: Optional[IdPositivo] = None
    apellido_paterno: str = Field(min_length=1, max_length=50)
    apellido_materno: str = Field(min_length=1, max_length=50)
    nombre: str = Field(min_length=1, max_length=100)
    id_puesto: IdPositivo
    expediente_tecnico_cobre: Optional[str] = Field(
        default=None, max_length=50)
    expediente_tecnico_fo: Optional[str] = Field(default=None, max_length=50)
    id_area: IdPositivo
    cope: str = Field(min_length=1, max_length=50)
    nss: str = Field(min_length=1, max_length=20)
    rfc: str = Field(min_length=1, max_length=20)
    direccion: Optional[str] = None


class PersonalResponse(BaseModel):
    id: int
    apellido_paterno: str
    apellido_materno: str
    nombre: str
    id_puesto: int
    expediente_tecnico_cobre: Optional[str] = None
    expediente_tecnico_fo: Optional[str] = None
    id_area: int
    cope: str
    nss: Optional[str] = None
    rfc: Optional[str] = None
    direccion: Optional[str] = None
    empresa_id: int
    estado: bool


class AdminBase(DatosBase):
    apellido_paterno: str = Field(min_length=1, max_length=50)
    apellido_materno: str = Field(max_length=50)
    nombre: str = Field(min_length=1, max_length=100)
    id_puesto: IdPositivo
    id_area: IdPositivo
    correo: str = Field(min_length=1, max_length=100)
    telefono: Optional[str] = Field(default=None, max_length=20)
    extension: Optional[str] = Field(default=None, max_length=10)
    direccion: Optional[str] = None


class DirectivoBase(DatosBase):
    nombre: str = Field(min_length=1, max_length=100)
    apellido_paterno: str = Field(min_length=1, max_length=100)
    apellido_materno: Optional[str] = Field(default=None, max_length=100)
    puesto: Optional[str] = Field(default=None, max_length=100)
    id_puesto: Optional[IdPositivo] = None
    id_area: IdPositivo
    telefono: Optional[str] = Field(default=None, max_length=15)
    correo: Optional[str] = Field(default=None, max_length=100)


class EstadoRequest(BaseModel):
    estado: bool


class AreaBase(BaseModel):
    id: int
    nombre: str


class CopeBase(BaseModel):
    cope: str


class PuestoResponse(BaseModel):
    id: int
    nombre: str
    tipo: str
    descripcion: Optional[str] = None


# =====================================================
# AUTORIZACIÓN Y CATÁLOGOS
# =====================================================

def require_gestion_operativa(user: User = Depends(current_user)) -> User:
    if user.rol not in ("Admin", "Personal Administrativo"):
        raise HTTPException(
            403, "No tiene permisos para administrar personal operativo")
    return user


def validar_rol_consulta(user: User):
    if user.rol not in ("Admin", "Personal Administrativo", "Personal Técnico"):
        raise HTTPException(403, "Rol no autorizado")


def validar_alcance_area(user: User, area_id: int):
    validar_rol_consulta(user)
    if user.rol != "Admin" and user.id_area != area_id:
        raise HTTPException(
            403, "No tiene autorización para acceder a esta área")


def areas_autorizadas(user: User):
    validar_rol_consulta(user)
    if user.rol != "Admin" and user.id_area is None:
        return []
    sql = """
        SELECT a.id
        FROM empresa_areas ea
        JOIN areas_trabajo a ON a.id = ea.area_id
        WHERE ea.empresa_id = %s AND ea.estado IS TRUE AND a.estado IS TRUE
    """
    params = [user.empresa_id]
    if user.rol != "Admin":
        sql += " AND a.id = %s"
        params.append(user.id_area)
    with DatabaseManager("Áreas") as db:
        ids = [r["id"] for r in db.execute_query(sql, tuple(params))]
    if not ids:
        return []
    with DatabaseManager("Personal") as db:
        return db.execute_query('''
            SELECT id, "Nombre del Área" AS nombre
            FROM areas WHERE id = ANY(%s) AND "Estado" IS TRUE
            ORDER BY "Nombre del Área"
        ''', (ids,))


def validar_area(user: User, area_id: int):
    validar_alcance_area(user, area_id)
    if not any(row["id"] == area_id for row in areas_autorizadas(user)):
        raise HTTPException(
            403, "Área inactiva o no autorizada para esta empresa")


def copes_autorizados(user: User, area_id: int):
    validar_area(user, area_id)
    with DatabaseManager("Áreas") as db:
        return db.execute_query('''
            SELECT c."Copé" AS cope
            FROM empresa_copes ec
            JOIN empresa_areas ea ON ea.empresa_id = ec.empresa_id
                AND ea.area_id = ec.area_id
            JOIN areas_trabajo a ON a.id = ec.area_id
            JOIN copes c ON c.id = ec.cope_id AND c.area_id = ec.area_id
            WHERE ec.empresa_id = %s AND ec.area_id = %s
                AND ec.estado IS TRUE AND ea.estado IS TRUE
                AND a.estado IS TRUE AND c.estado IS TRUE
            ORDER BY c."Copé"
        ''', (user.empresa_id, area_id))


def validar_cope(user: User, area_id: int, cope: str):
    if not any(row["cope"] == cope for row in copes_autorizados(user, area_id)):
        raise HTTPException(
            403, "COPE inactivo o no autorizado para esta empresa y área")


def validar_puesto(cursor, empresa_id: int, puesto_id: int, tipo: TipoPuesto):
    cursor.execute('''
        SELECT p.id, p."Nombre del Puesto" AS nombre
        FROM empresa_puestos ep JOIN puestos p ON p.id = ep.puesto_id
        WHERE ep.empresa_id = %s AND p.id = %s
            AND ep.estado IS TRUE AND p.estado IS TRUE
            AND lower(btrim(p."Tipo de Puesto")) = lower(%s)
        FOR SHARE OF ep, p
    ''', (empresa_id, puesto_id, tipo))
    puesto = cursor.fetchone()
    if not puesto:
        raise HTTPException(
            400, "Puesto inactivo, no autorizado o incompatible con el tipo de personal")
    return puesto


@router.get("/areas", response_model=list[AreaBase])
def obtener_areas(user: User = Depends(current_user)):
    return areas_autorizadas(user)


@router.get("/areas/{area_id}/copes", response_model=list[CopeBase])
def obtener_copes_por_area(area_id: IdRuta, user: User = Depends(current_user)):
    return copes_autorizados(user, area_id)


@router.get("/puestos", response_model=list[PuestoResponse])
def obtener_puestos(tipo: Optional[TipoPuesto] = None,
                    user: User = Depends(require_gestion_operativa)):
    sql = '''
        SELECT p.id, p."Nombre del Puesto" AS nombre,
            p."Tipo de Puesto" AS tipo, p."Descripción" AS descripcion
        FROM empresa_puestos ep JOIN puestos p ON p.id = ep.puesto_id
        WHERE ep.empresa_id = %s AND ep.estado IS TRUE AND p.estado IS TRUE
    '''
    params = [user.empresa_id]
    if tipo is not None:
        sql += ' AND lower(btrim(p."Tipo de Puesto")) = lower(%s)'
        params.append(tipo)
    sql += ' ORDER BY p."Nombre del Puesto"'
    with DatabaseManager("Personal") as db:
        return db.execute_query(sql, tuple(params))


# =====================================================
# FUNCIONES DE PERSISTENCIA (tablas/columnas fijas)
# =====================================================

OPERATIVO_COLUMNAS = '''
    id, "Apellido Paterno" AS apellido_paterno,
    "Apellido Materno" AS apellido_materno, "Nombre (s)" AS nombre,
    id_puesto, "Expediente Técnico Cobre" AS expediente_tecnico_cobre,
    "Expediente Técnico F.O." AS expediente_tecnico_fo,
    id_area, "Cope" AS cope, "N.S.S." AS nss, "R.F.C." AS rfc,
    "Dirección" AS direccion, empresa_id, estado
'''
OPERATIVO_LIMITADO = '''
    id, "Apellido Paterno" AS apellido_paterno,
    "Apellido Materno" AS apellido_materno, "Nombre (s)" AS nombre,
    id_puesto, "Expediente Técnico Cobre" AS expediente_tecnico_cobre,
    "Expediente Técnico F.O." AS expediente_tecnico_fo,
    id_area, "Cope" AS cope, NULL::text AS nss, NULL::text AS rfc,
    NULL::text AS direccion, empresa_id, estado
'''
ADMIN_COLUMNAS = '''
    id, "Apellido Paterno" AS apellido_paterno,
    "Apellido Materno" AS apellido_materno, "Nombre (s)" AS nombre,
    id_puesto, id_area, "Correo Electrónico" AS correo,
    "Teléfono" AS telefono, "Extensión" AS extension, "Dirección" AS direccion,
    empresa_id, estado
'''
DIRECTIVO_COLUMNAS = '''
    id, nombre, apellido_paterno, apellido_materno, puesto, id_puesto,
    id_area, telefono, correo, empresa_id, COALESCE(estado, FALSE) AS estado
'''
TABLAS = {
    "operativo": ("personal_o", OPERATIVO_COLUMNAS),
    "admin": ("personal_admin", ADMIN_COLUMNAS),
    "directivo": ("personal_directivo", DIRECTIVO_COLUMNAS),
}
OPERATIVO_CAMPOS = (
    ('apellido_paterno', '"Apellido Paterno"'), ('apellido_materno', '"Apellido Materno"'),
    ('nombre', '"Nombre (s)"'), ('id_puesto', 'id_puesto'),
    ('expediente_tecnico_cobre', '"Expediente Técnico Cobre"'),
    ('expediente_tecnico_fo', '"Expediente Técnico F.O."'), ('id_area', 'id_area'),
    ('cope', '"Cope"'), ('nss', '"N.S.S."'), ('rfc',
                                              '"R.F.C."'), ('direccion', '"Dirección"'),
)
ADMIN_CAMPOS = (
    ('apellido_paterno', '"Apellido Paterno"'), ('apellido_materno', '"Apellido Materno"'),
    ('nombre', '"Nombre (s)"'), ('id_puesto', 'id_puesto'), ('id_area', 'id_area'),
    ('correo', '"Correo Electrónico"'), ('telefono', '"Teléfono"'),
    ('extension', '"Extensión"'), ('direccion', '"Dirección"'),
)
DIRECTIVO_CAMPOS = tuple((c, c) for c in (
    'nombre', 'apellido_paterno', 'apellido_materno', 'puesto', 'id_puesto',
    'id_area', 'telefono', 'correo'
))
CAMPOS = {"operativo": OPERATIVO_CAMPOS,
          "admin": ADMIN_CAMPOS, "directivo": DIRECTIVO_CAMPOS}
TIPOS = {"operativo": "Operativo",
         "admin": "Administrativo", "directivo": "Directivo"}


def obtener_registro(cursor, clase, id_personal, user, bloquear=False):
    tabla, columnas = TABLAS[clase]
    sql = f"SELECT {columnas} FROM {tabla} WHERE empresa_id = %s AND id = %s"
    params = [user.empresa_id, id_personal]
    if user.rol != "Admin":
        sql += " AND id_area = %s"
        params.append(user.id_area)
    if bloquear:
        sql += " FOR UPDATE"
    cursor.execute(sql, tuple(params))
    row = cursor.fetchone()
    if not row:
        raise HTTPException(404, "Personal no encontrado")
    return row


def validar_datos(cursor, clase, datos, user, cache_geo=None):
    valores = datos.model_dump()
    area = valores["id_area"]
    if clase == "operativo":
        clave = (area, valores["cope"])
        if cache_geo is None or clave not in cache_geo:
            validar_cope(user, area, valores["cope"])
            if cache_geo is not None:
                cache_geo.add(clave)
    else:
        validar_area(user, area)
    puesto_id = valores["id_puesto"]
    if puesto_id is not None:
        puesto = validar_puesto(cursor, user.empresa_id,
                                puesto_id, TIPOS[clase])
        if clase == "directivo":
            valores["puesto"] = puesto["nombre"]
    elif clase == "directivo" and not valores["puesto"]:
        raise HTTPException(
            400, "Indique un puesto descriptivo o seleccione un puesto del catálogo")
    return valores


def insertar(cursor, clase, datos, user, cache_geo=None):
    tabla, columnas = TABLAS[clase]
    campos = CAMPOS[clase]
    valores = validar_datos(cursor, clase, datos, user, cache_geo)
    nombres = ", ".join(col for _, col in campos)
    placeholders = ", ".join(["%s"] * (len(campos) + 1))
    params = [user.empresa_id] + [valores[key] for key, _ in campos]
    cursor.execute(
        f"INSERT INTO {tabla} (empresa_id, {nombres}) VALUES ({placeholders}) RETURNING {columnas}", tuple(params))
    return cursor.fetchone()


def verificar_cambio_area(cursor, clase, anterior, nueva_area, user):
    if anterior["id_area"] == nueva_area or clase == "directivo":
        return
    campo = "id_personal_operativo" if clase == "operativo" else "id_personal_admin"
    cursor.execute(f"SELECT 1 FROM usuario_empresas WHERE empresa_id = %s AND {campo} = %s LIMIT 1",
                   (user.empresa_id, anterior["id"]))
    if cursor.fetchone():
        raise HTTPException(
            409, "El colaborador tiene una cuenta vinculada. Coordine primero el cambio de área de su membresía")


def proteger_personal_vinculado(cursor, clase, id_personal, user, baja=False):
    if clase == "directivo":
        return
    campo = "id_personal_operativo" if clase == "operativo" else "id_personal_admin"
    cursor.execute(f"""
        SELECT u.es_admin_global, ue.rol
        FROM usuario_empresas ue JOIN usuarios u ON u.id = ue.usuario_id
        WHERE ue.empresa_id = %s AND ue.{campo} = %s
    """, (user.empresa_id, id_personal))
    for cuenta in cursor.fetchall():
        if cuenta["es_admin_global"] and (baja or user.rol != "Admin"):
            raise HTTPException(
                403, "El colaborador está vinculado a una cuenta global protegida")
        if cuenta["rol"] == "Admin" and user.rol != "Admin":
            raise HTTPException(
                403, "El colaborador está vinculado a una cuenta administrativa protegida")


def actualizar(clase, id_personal, datos, user):
    tabla, columnas = TABLAS[clase]
    campos = CAMPOS[clase]
    with DatabaseManager("Personal") as db:
        with db.get_cursor() as cursor:
            anterior = obtener_registro(
                cursor, clase, id_personal, user, bloquear=True)
            proteger_personal_vinculado(cursor, clase, id_personal, user)
            valores = validar_datos(cursor, clase, datos, user)
            verificar_cambio_area(cursor, clase, anterior,
                                  valores["id_area"], user)
            asignaciones = ", ".join(f"{col} = %s" for _, col in campos)
            params = [valores[key]
                      for key, _ in campos] + [user.empresa_id, id_personal]
            cursor.execute(
                f"UPDATE {tabla} SET {asignaciones}, updated_at = CURRENT_TIMESTAMP WHERE empresa_id = %s AND id = %s RETURNING {columnas}", tuple(params))
            return cursor.fetchone()


def detalle(clase, id_personal, user):
    with DatabaseManager("Personal") as db:
        with db.get_cursor() as cursor:
            row = obtener_registro(cursor, clase, id_personal, user)
    if user.rol != "Admin":
        validar_area(user, row["id_area"])
    return row


def cambiar_estado(clase, id_personal, estado, user):
    tabla, columnas = TABLAS[clase]
    with DatabaseManager("Personal") as db:
        with db.get_cursor() as cursor:
            anterior = obtener_registro(
                cursor, clase, id_personal, user, bloquear=True)
            proteger_personal_vinculado(
                cursor, clase, id_personal, user, baja=not estado)
            if user.rol != "Admin":
                validar_area(user, anterior["id_area"])
            if estado:
                if clase == "operativo":
                    validar_cope(user, anterior["id_area"], anterior["cope"])
                else:
                    validar_area(user, anterior["id_area"])
                if anterior["id_puesto"] is not None:
                    validar_puesto(cursor, user.empresa_id,
                                   anterior["id_puesto"], TIPOS[clase])
            cursor.execute(f"UPDATE {tabla} SET estado = %s, updated_at = CURRENT_TIMESTAMP WHERE empresa_id = %s AND id = %s RETURNING {columnas}",
                           (estado, user.empresa_id, id_personal))
            row = cursor.fetchone()

            # Revocar solo la membresía vinculada de esta empresa al pasar a baja.
            # El mismo cursor garantiza atomicidad; reactivar no recupera versiones antiguas.
            if clase in ("operativo", "admin") and anterior["estado"] is True and not estado:
                campo = "id_personal_operativo" if clase == "operativo" else "id_personal_admin"
                cursor.execute(f"""
                    UPDATE usuario_empresas
                    SET session_version = session_version + 1,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE empresa_id = %s AND {campo} = %s
                """, (user.empresa_id, id_personal))
            return row


def listar_categoria(clase, area_id, incluir_inactivos, user):
    tabla, columnas = TABLAS[clase]
    sql = f"SELECT {columnas} FROM {tabla} WHERE empresa_id = %s"
    params = [user.empresa_id]
    if area_id is not None:
        validar_area(user, area_id)
        sql += " AND id_area = %s"
        params.append(area_id)
    if not incluir_inactivos:
        sql += " AND estado IS TRUE"
    sql += " ORDER BY id"
    with DatabaseManager("Personal") as db:
        return db.execute_query(sql, tuple(params))


# =====================================================
# PERSONAL OPERATIVO
# =====================================================

@router.get("/", response_model=list[PersonalResponse])
def obtener_personal_por_area_cope(area_id: Annotated[int, Query(gt=0)],
                                   cope: Annotated[str, Query(min_length=1)],
                                   incluir_inactivos: bool = False,
                                   user: User = Depends(current_user)):
    validar_rol_consulta(user)
    validar_cope(user, area_id, cope)
    tecnico = user.rol == "Personal Técnico"
    if tecnico and incluir_inactivos:
        raise HTTPException(
            403, "No tiene permisos para consultar personal inactivo")
    columnas = OPERATIVO_LIMITADO if tecnico else OPERATIVO_COLUMNAS
    sql = f'SELECT {columnas} FROM personal_o WHERE empresa_id = %s AND id_area = %s AND "Cope" = %s'
    if not incluir_inactivos:
        sql += " AND estado IS TRUE"
    sql += ' ORDER BY "Apellido Paterno", "Apellido Materno", "Nombre (s)", id'
    with DatabaseManager("Personal") as db:
        return db.execute_query(sql, (user.empresa_id, area_id, cope))


@router.post("/", response_model=PersonalResponse)
def crear_personal(personal: PersonalCreate, user: User = Depends(require_gestion_operativa)):
    with DatabaseManager("Personal") as db:
        with db.get_cursor() as cursor:
            return insertar(cursor, "operativo", personal, user)


@router.post("/importar-excel")
def importar_personal_excel(datos: list[PersonalCreate], user: User = Depends(require_gestion_operativa)):
    cache_geo = set()
    with DatabaseManager("Personal") as db:
        with db.get_cursor() as cursor:
            for indice, personal in enumerate(datos, start=1):
                try:
                    insertar(cursor, "operativo", personal, user, cache_geo)
                except HTTPException as exc:
                    raise HTTPException(
                        exc.status_code, f"Registro {indice}: {exc.detail}") from exc
    return {"message": f"{len(datos)} registros importados correctamente"}


@router.get("/operativo/{id_personal}", response_model=PersonalResponse)
def obtener_operativo(id_personal: IdRuta, user: User = Depends(require_gestion_operativa)):
    return detalle("operativo", id_personal, user)


@router.put("/operativo/{id_personal}", response_model=PersonalResponse)
def actualizar_operativo(id_personal: IdRuta, datos: PersonalCreate,
                         user: User = Depends(require_gestion_operativa)):
    return actualizar("operativo", id_personal, datos, user)


@router.patch("/operativo/{id_personal}/estado", response_model=PersonalResponse)
def estado_operativo(id_personal: IdRuta, datos: EstadoRequest,
                     user: User = Depends(require_gestion_operativa)):
    return cambiar_estado("operativo", id_personal, datos.estado, user)


@router.delete("/{id_personal}")
def eliminar_personal(id_personal: IdRuta, user: User = Depends(require_gestion_operativa)):
    # Ruta de compatibilidad Desktop. No elimina el registro físicamente.
    row = cambiar_estado("operativo", id_personal, False, user)
    return {"message": "Personal dado de baja correctamente", "id": row["id"], "estado": row["estado"]}


# =====================================================
# PERSONAL ADMINISTRATIVO
# =====================================================

@router.get("/admin")
def listar_admin(area_id: Annotated[Optional[int], Query(gt=0)] = None,
                 incluir_inactivos: bool = False, user: User = Depends(require_admin)):
    return listar_categoria("admin", area_id, incluir_inactivos, user)


@router.post("/admin")
def crear_admin(admin: AdminBase, user: User = Depends(require_admin)):
    with DatabaseManager("Personal") as db:
        with db.get_cursor() as cursor:
            row = insertar(cursor, "admin", admin, user)
    return {"message": "Personal administrativo registrado correctamente", "id": row["id"], "empresa_id": user.empresa_id}


@router.get("/admin/{id_personal}")
def obtener_admin(id_personal: IdRuta, user: User = Depends(require_admin)):
    return detalle("admin", id_personal, user)


@router.put("/admin/{id_personal}")
def actualizar_admin(id_personal: IdRuta, datos: AdminBase, user: User = Depends(require_admin)):
    return actualizar("admin", id_personal, datos, user)


@router.patch("/admin/{id_personal}/estado")
def estado_admin(id_personal: IdRuta, datos: EstadoRequest, user: User = Depends(require_admin)):
    return cambiar_estado("admin", id_personal, datos.estado, user)


# =====================================================
# PERSONAL DIRECTIVO
# =====================================================

@router.get("/directivos")
def listar_directivos(area_id: Annotated[Optional[int], Query(gt=0)] = None,
                      incluir_inactivos: bool = False, user: User = Depends(require_admin)):
    return listar_categoria("directivo", area_id, incluir_inactivos, user)


@router.post("/directivos", status_code=201)
def crear_directivo(datos: DirectivoBase, user: User = Depends(require_admin)):
    with DatabaseManager("Personal") as db:
        with db.get_cursor() as cursor:
            return insertar(cursor, "directivo", datos, user)


@router.get("/directivos/{id_personal}")
def obtener_directivo(id_personal: IdRuta, user: User = Depends(require_admin)):
    return detalle("directivo", id_personal, user)


@router.put("/directivos/{id_personal}")
def actualizar_directivo(id_personal: IdRuta, datos: DirectivoBase, user: User = Depends(require_admin)):
    return actualizar("directivo", id_personal, datos, user)


@router.patch("/directivos/{id_personal}/estado")
def estado_directivo(id_personal: IdRuta, datos: EstadoRequest, user: User = Depends(require_admin)):
    return cambiar_estado("directivo", id_personal, datos.estado, user)
