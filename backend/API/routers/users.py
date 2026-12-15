
import bcrypt

from typing import Optional, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from .auth import require_admin, require_global_admin
from db.models.user import User
from db.database_Manager import DatabaseManager


router = APIRouter(
    prefix="/users",
    tags=["users"]
)


# =====================================================
# MODELOS
# =====================================================

RolUsuario = Literal[
    "Admin",
    "Personal Administrativo",
    "Personal Técnico"
]


def validar_password(password: str) -> str:

    if len(password) < 8:
        raise ValueError(
            "La contraseña debe contener al menos 8 caracteres"
        )

    if len(password.encode("utf-8")) > 72:
        raise ValueError(
            "La contraseña supera el límite permitido por bcrypt"
        )

    return password


class MembershipCreate(BaseModel):

    rol: RolUsuario

    id_area: Optional[int] = Field(
        default=None, gt=0
    )

    id_personal_admin: Optional[int] = Field(
        default=None, gt=0
    )

    id_personal_operativo: Optional[int] = Field(
        default=None, gt=0
    )


class UserCreate(MembershipCreate):

    nombre: str = Field(
        min_length=1,
        max_length=50
    )

    usuario: str = Field(
        min_length=1,
        max_length=50
    )

    password: str

    @field_validator("nombre", "usuario")
    @classmethod
    def limpiar_texto(cls, value: str):

        value = value.strip()

        if not value:
            raise ValueError(
                "El campo no puede estar vacío"
            )

        return value

    @field_validator("password")
    @classmethod
    def comprobar_password(cls, value: str):

        return validar_password(value)


class ResetPasswordRequest(BaseModel):

    nueva_password: str

    @field_validator("nueva_password")
    @classmethod
    def comprobar_password(cls, value: str):

        return validar_password(value)


class EmpresaMembershipCreate(MembershipCreate):

    empresa_id: int = Field(gt=0)


# =====================================================
# FUNCIONES AUXILIARES
# =====================================================

def generar_hash(password: str) -> str:

    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")


def usuario_no_encontrado():

    return HTTPException(
        status_code=404,
        detail="Usuario no encontrado"
    )


def permiso_denegado():

    return HTTPException(
        status_code=403,
        detail="No tiene autorización para realizar esta operación"
    )


# =====================================================
# VALIDAR EMPRESA
# =====================================================

def validar_empresa(cursor, empresa_id: int):

    cursor.execute(
        """
        SELECT id, nombre
        FROM empresas
        WHERE id = %s
            AND estado = TRUE
        """,
        (empresa_id,)
    )

    empresa = cursor.fetchone()

    if not empresa:

        raise HTTPException(
            status_code=404,
            detail="Empresa inexistente o inactiva"
        )

    return empresa


# =====================================================
# VALIDAR ÁREA EMPRESARIAL
# =====================================================

def validar_area(
    cursor,
    empresa_id: int,
    id_area: Optional[int]
):

    if id_area is None:
        return

    # Validar catálogo de Personal
    cursor.execute(
        """
        SELECT id
        FROM areas
        WHERE id = %s
            AND "Estado" = TRUE
        """,
        (id_area,)
    )

    if not cursor.fetchone():

        raise HTTPException(
            status_code=400,
            detail="El área no existe o está inactiva"
        )

    # Validar autorización en la base de datos Áreas
    query = """
        SELECT ea.area_id
        FROM empresa_areas ea

        INNER JOIN areas_trabajo a
            ON a.id = ea.area_id

        WHERE ea.empresa_id = %s
            AND ea.area_id = %s
            AND ea.estado = TRUE
            AND a.estado = TRUE
    """

    with DatabaseManager("Áreas") as db:

        resultado = db.execute_query(
            query,
            (empresa_id, id_area)
        )

    if not resultado:

        raise HTTPException(
            status_code=400,
            detail="El área no está autorizada para esta empresa"
        )


# =====================================================
# VALIDAR PERSONAL ASOCIADO
# =====================================================

def validar_personal(
    cursor,
    empresa_id: int,
    datos: MembershipCreate
):

    admin_id = datos.id_personal_admin
    operativo_id = datos.id_personal_operativo

    if admin_id is not None and operativo_id is not None:

        raise HTTPException(
            status_code=400,
            detail="No puede vincular dos tipos de personal"
        )

    if datos.rol != "Admin" and datos.id_area is None:

        raise HTTPException(
            status_code=400,
            detail="El rol seleccionado requiere un área"
        )

    if datos.rol == "Personal Técnico":

        if operativo_id is None:

            raise HTTPException(
                status_code=400,
                detail="Debe seleccionar un técnico operativo"
            )

    if datos.rol == "Personal Administrativo":

        if admin_id is None:

            raise HTTPException(
                status_code=400,
                detail="Debe seleccionar personal administrativo"
            )

    if admin_id is not None:

        cursor.execute(
            """
            SELECT id, id_area
            FROM personal_admin
            WHERE id = %s
                AND empresa_id = %s
                AND estado = TRUE
            FOR UPDATE
            """,
            (admin_id, empresa_id)
        )

        personal = cursor.fetchone()

        if not personal:

            raise HTTPException(
                status_code=400,
                detail="Personal administrativo no válido"
            )

        if personal["id_area"] != datos.id_area:

            raise HTTPException(
                status_code=400,
                detail="El área no coincide con la del colaborador"
            )

        cursor.execute(
            """
            SELECT id
            FROM usuario_empresas
            WHERE empresa_id = %s
                AND id_personal_admin = %s
            """,
            (empresa_id, admin_id)
        )

        if cursor.fetchone():

            raise HTTPException(
                status_code=409,
                detail="El colaborador ya tiene una cuenta asignada"
            )

    if operativo_id is not None:

        cursor.execute(
            """
            SELECT id, id_area
            FROM personal_o
            WHERE id = %s
                AND empresa_id = %s
                AND estado = TRUE
            FOR UPDATE
            """,
            (operativo_id, empresa_id)
        )

        personal = cursor.fetchone()

        if not personal:

            raise HTTPException(
                status_code=400,
                detail="Personal operativo no válido"
            )

        if personal["id_area"] != datos.id_area:

            raise HTTPException(
                status_code=400,
                detail="El área no coincide con la del técnico"
            )

        cursor.execute(
            """
            SELECT id
            FROM usuario_empresas
            WHERE empresa_id = %s
                AND id_personal_operativo = %s
            """,
            (empresa_id, operativo_id)
        )

        if cursor.fetchone():

            raise HTTPException(
                status_code=409,
                detail="El técnico ya tiene una cuenta asignada"
            )


# =====================================================
# INSERTAR MEMBRESÍA
# =====================================================

def insertar_membresia(
    cursor,
    usuario_id: int,
    empresa_id: int,
    datos: MembershipCreate
):

    cursor.execute(
        """
        INSERT INTO usuario_empresas (
            usuario_id,
            empresa_id,
            rol,
            estado,
            id_area,
            id_personal_admin,
            id_personal_operativo
        )
        VALUES (%s, %s, %s, TRUE, %s, %s, %s)
        RETURNING id
        """,
        (
            usuario_id,
            empresa_id,
            datos.rol,
            datos.id_area,
            datos.id_personal_admin,
            datos.id_personal_operativo
        )
    )

    return cursor.fetchone()["id"]


# =====================================================
# BLOQUEAR Y CONSULTAR CUENTA GLOBAL
# =====================================================

def obtener_cuenta(cursor, usuario_id: int):

    cursor.execute(
        """
        SELECT
            id,
            usuario,
            nombre,
            estado,
            es_admin_global
        FROM usuarios
        WHERE id = %s
        FOR UPDATE
        """,
        (usuario_id,)
    )

    cuenta = cursor.fetchone()

    if not cuenta:
        raise usuario_no_encontrado()

    return cuenta


def obtener_membresia(
    cursor,
    usuario_id: int,
    empresa_id: int
):

    cursor.execute(
        """
        SELECT id, rol, estado
        FROM usuario_empresas
        WHERE usuario_id = %s
            AND empresa_id = %s
        FOR UPDATE
        """,
        (usuario_id, empresa_id)
    )

    membresia = cursor.fetchone()

    if not membresia:
        raise usuario_no_encontrado()

    return membresia


def proteger_cuenta_global(cuenta):

    if cuenta["es_admin_global"]:

        raise HTTPException(
            status_code=403,
            detail="La cuenta tiene protección administrativa global"
        )


# =====================================================
# LISTAR USUARIOS DE LA EMPRESA ACTIVA
# =====================================================

@router.get("/")
def listar_usuarios(
    user: User = Depends(require_admin)
):

    query = """
        SELECT
            u.id,
            ue.id AS membresia_id,
            u.nombre,
            u.usuario,
            ue.rol,

            (
                u.estado AND ue.estado
            ) AS estado,

            u.estado AS estado_global,
            ue.estado AS estado_empresa,

            u.es_admin_global,

            ue.empresa_id,
            e.nombre AS empresa_nombre,

            ue.id_area,
            a."Nombre del Área" AS area,

            ue.id_personal_admin,
            ue.id_personal_operativo

        FROM usuario_empresas ue

        INNER JOIN usuarios u
            ON u.id = ue.usuario_id

        INNER JOIN empresas e
            ON e.id = ue.empresa_id

        LEFT JOIN areas a
            ON a.id = ue.id_area

        WHERE ue.empresa_id = %s

        ORDER BY u.nombre
    """

    with DatabaseManager("Personal") as db:

        return db.execute_query(
            query,
            (user.empresa_id,)
        )


# =====================================================
# PERSONAL DISPONIBLE DE LA EMPRESA ACTIVA
# =====================================================

@router.get("/personal_disponible")
def personal_sin_cuenta(
    user: User = Depends(require_admin)
):

    q_admin = """
        SELECT
            pa.id,
            pa."Nombre (s)" AS nombre,
            pa."Apellido Paterno" AS apellido,
            'Admin/Directivo' AS tipo,
            pa.id_area

        FROM personal_admin pa

        WHERE pa.empresa_id = %s
            AND pa.estado = TRUE

            AND NOT EXISTS (
                SELECT 1
                FROM usuario_empresas ue
                WHERE ue.empresa_id = pa.empresa_id
                    AND ue.id_personal_admin = pa.id
            )

        ORDER BY pa."Apellido Paterno"
    """

    q_operativo = """
        SELECT
            po.id,
            po."Nombre (s)" AS nombre,
            po."Apellido Paterno" AS apellido,
            'Operativo' AS tipo,
            po.id_area

        FROM personal_o po

        WHERE po.empresa_id = %s
            AND po.estado = TRUE

            AND NOT EXISTS (
                SELECT 1
                FROM usuario_empresas ue
                WHERE ue.empresa_id = po.empresa_id
                    AND ue.id_personal_operativo = po.id
            )

        ORDER BY po."Apellido Paterno"
    """

    with DatabaseManager("Personal") as db:

        admins = db.execute_query(
            q_admin,
            (user.empresa_id,)
        )

        operativos = db.execute_query(
            q_operativo,
            (user.empresa_id,)
        )

    return {
        "admins": admins,
        "operativos": operativos
    }


# =====================================================
# CREAR USUARIO Y MEMBRESÍA EMPRESARIAL
# =====================================================

@router.post("/", status_code=201)
def crear_usuario(
    usr: UserCreate,
    user: User = Depends(require_admin)
):

    # Solo un administrador global puede crear
    # nuevas cuentas con rol empresarial Admin.
    if usr.rol == "Admin" and not user.es_admin_global:
        raise permiso_denegado()

    hashed_password = generar_hash(usr.password)

    with DatabaseManager("Personal") as db:

        with db.get_cursor() as cursor:

            validar_empresa(
                cursor,
                user.empresa_id
            )

            validar_area(
                cursor,
                user.empresa_id,
                usr.id_area
            )

            validar_personal(
                cursor,
                user.empresa_id,
                usr
            )

            cursor.execute(
                """
                SELECT id
                FROM usuarios
                WHERE usuario = %s
                """,
                (usr.usuario,)
            )

            if cursor.fetchone():

                raise HTTPException(
                    status_code=409,
                    detail="El nombre de usuario ya está registrado"
                )

            # Las columnas antiguas se conservan
            # únicamente por compatibilidad.
            cursor.execute(
                """
                INSERT INTO usuarios (
                    nombre,
                    usuario,
                    "contraseña",
                    rol,
                    estado,
                    id_area,
                    id_personal_admin,
                    id_personal_operativo,
                    es_admin_global
                )
                VALUES (
                    %s, %s, %s, %s, TRUE,
                    %s, %s, %s, FALSE
                )
                RETURNING id
                """,
                (
                    usr.nombre,
                    usr.usuario,
                    hashed_password,
                    usr.rol,
                    usr.id_area,
                    usr.id_personal_admin,
                    usr.id_personal_operativo
                )
            )

            usuario_id = cursor.fetchone()["id"]

            membresia_id = insertar_membresia(
                cursor,
                usuario_id,
                user.empresa_id,
                usr
            )

    return {
        "message": "Usuario creado exitosamente",
        "id": usuario_id,
        "membresia_id": membresia_id,
        "empresa_id": user.empresa_id
    }


# =====================================================
# RESTABLECER CONTRASEÑA EMPRESARIAL
# =====================================================

@router.put("/{id_usuario}/reset-password")
def resetear_password(
    id_usuario: int,
    req: ResetPasswordRequest,
    user: User = Depends(require_admin)
):

    if id_usuario == user.id:

        raise HTTPException(
            status_code=400,
            detail="Utilice el procedimiento de cambio de contraseña personal"
        )

    hashed_password = generar_hash(
        req.nueva_password
    )

    with DatabaseManager("Personal") as db:

        with db.get_cursor() as cursor:

            cuenta = obtener_cuenta(
                cursor,
                id_usuario
            )

            membresia = obtener_membresia(
                cursor,
                id_usuario,
                user.empresa_id
            )

            proteger_cuenta_global(cuenta)

            if membresia["rol"] == "Admin":
                raise permiso_denegado()

            cursor.execute(
                """
                SELECT COUNT(*) AS total
                FROM usuario_empresas
                WHERE usuario_id = %s
                """,
                (id_usuario,)
            )

            total_empresas = cursor.fetchone()["total"]

            if total_empresas != 1:

                raise HTTPException(
                    status_code=403,
                    detail=(
                        "La cuenta pertenece a varias empresas. "
                        "Solicite la intervención de un "
                        "administrador global."
                    )
                )

            cursor.execute(
                """
                UPDATE usuarios
                SET "contraseña" = %s,
                    session_version = session_version + 1
                WHERE id = %s
                """,
                (hashed_password, id_usuario)
            )

    return {
        "message": "Contraseña actualizada correctamente"
    }


# =====================================================
# CAMBIAR ESTADO DE MEMBRESÍA EMPRESARIAL
# =====================================================

@router.put("/{id_usuario}/toggle-status")
def cambiar_estado(
    id_usuario: int,
    user: User = Depends(require_admin)
):

    if id_usuario == user.id:

        raise HTTPException(
            status_code=400,
            detail="No puede modificar su propia membresía"
        )

    with DatabaseManager("Personal") as db:

        with db.get_cursor() as cursor:

            cuenta = obtener_cuenta(
                cursor,
                id_usuario
            )

            membresia = obtener_membresia(
                cursor,
                id_usuario,
                user.empresa_id
            )

            proteger_cuenta_global(cuenta)

            if (
                membresia["rol"] == "Admin"
                and not user.es_admin_global
            ):
                raise permiso_denegado()

            cursor.execute(
                """
                UPDATE usuario_empresas
                SET estado = NOT estado,
                    session_version = session_version + 1,
                    updated_at = CURRENT_TIMESTAMP
                WHERE usuario_id = %s
                    AND empresa_id = %s
                RETURNING estado
                """,
                (id_usuario, user.empresa_id)
            )

            nuevo_estado = cursor.fetchone()["estado"]

    return {
        "message": "Estado empresarial modificado",
        "empresa_id": user.empresa_id,
        "estado": nuevo_estado
    }


# =====================================================
# ADMINISTRACIÓN GLOBAL
# =====================================================

@router.get("/global")
def listar_usuarios_globales(
    user: User = Depends(require_global_admin)
):

    query = """
        SELECT
            u.id,
            u.nombre,
            u.usuario,
            u.estado,
            u.es_admin_global,

            COUNT(ue.id) AS total_empresas,

            COUNT(ue.id) FILTER (
                WHERE ue.estado = TRUE
                    AND e.estado = TRUE
            ) AS membresias_activas

        FROM usuarios u

        LEFT JOIN usuario_empresas ue
            ON ue.usuario_id = u.id

        LEFT JOIN empresas e
            ON e.id = ue.empresa_id

        GROUP BY
            u.id,
            u.nombre,
            u.usuario,
            u.estado,
            u.es_admin_global

        ORDER BY u.nombre
    """

    with DatabaseManager("Personal") as db:

        return db.execute_query(query)


# =====================================================
# CONSULTAR EMPRESAS ACTIVAS
# =====================================================

@router.get("/global/companies")
def listar_empresas_globales(
    user: User = Depends(require_global_admin)
):

    query = """
        SELECT
            id AS empresa_id,
            nombre AS empresa_nombre,
            estado
        FROM empresas
        WHERE estado = TRUE
        ORDER BY nombre
    """

    with DatabaseManager("Personal") as db:

        return db.execute_query(query)


# =====================================================
# CONSULTAR MEMBRESÍAS DE UNA CUENTA
# =====================================================

@router.get("/global/{id_usuario}/memberships")
def listar_membresias(
    id_usuario: int,
    user: User = Depends(require_global_admin)
):

    with DatabaseManager("Personal") as db:

        with db.get_cursor() as cursor:

            cursor.execute(
                """
                SELECT id
                FROM usuarios
                WHERE id = %s
                """,
                (id_usuario,)
            )

            if not cursor.fetchone():
                raise usuario_no_encontrado()

            cursor.execute(
                """
                SELECT
                    ue.id AS membresia_id,
                    ue.usuario_id,
                    ue.empresa_id,
                    e.nombre AS empresa_nombre,
                    e.estado AS empresa_activa,
                    ue.rol,
                    ue.estado,
                    ue.id_area,
                    a."Nombre del Área" AS area_name,
                    ue.id_personal_admin,
                    ue.id_personal_operativo

                FROM usuario_empresas ue

                INNER JOIN empresas e
                    ON e.id = ue.empresa_id

                LEFT JOIN areas a
                    ON a.id = ue.id_area

                WHERE ue.usuario_id = %s

                ORDER BY e.nombre
                """,
                (id_usuario,)
            )

            return cursor.fetchall()


# =====================================================
# ASIGNAR EMPRESA ADICIONAL
# =====================================================

@router.post(
    "/global/{id_usuario}/memberships",
    status_code=201
)
def asignar_empresa(
    id_usuario: int,
    datos: EmpresaMembershipCreate,
    user: User = Depends(require_global_admin)
):

    with DatabaseManager("Personal") as db:

        with db.get_cursor() as cursor:

            cuenta = obtener_cuenta(
                cursor,
                id_usuario
            )

            proteger_cuenta_global(cuenta)

            if not cuenta["estado"]:

                raise HTTPException(
                    status_code=409,
                    detail="La cuenta global está inactiva"
                )

            validar_empresa(
                cursor,
                datos.empresa_id
            )

            cursor.execute(
                """
                SELECT id
                FROM usuario_empresas
                WHERE usuario_id = %s
                    AND empresa_id = %s
                """,
                (id_usuario, datos.empresa_id)
            )

            if cursor.fetchone():

                raise HTTPException(
                    status_code=409,
                    detail="El usuario ya tiene una membresía en esta empresa"
                )

            validar_area(
                cursor,
                datos.empresa_id,
                datos.id_area
            )

            validar_personal(
                cursor,
                datos.empresa_id,
                datos
            )

            membresia_id = insertar_membresia(
                cursor,
                id_usuario,
                datos.empresa_id,
                datos
            )

    return {
        "message": "Empresa asignada correctamente",
        "usuario_id": id_usuario,
        "empresa_id": datos.empresa_id,
        "membresia_id": membresia_id
    }


# =====================================================
# CAMBIAR ESTADO GLOBAL
# =====================================================

@router.put("/global/{id_usuario}/toggle-status")
def cambiar_estado_global(
    id_usuario: int,
    user: User = Depends(require_global_admin)
):

    if id_usuario == user.id:

        raise HTTPException(
            status_code=400,
            detail="No puede modificar su propio estado global"
        )

    with DatabaseManager("Personal") as db:

        with db.get_cursor() as cursor:

            cuenta = obtener_cuenta(
                cursor,
                id_usuario
            )

            proteger_cuenta_global(cuenta)

            cursor.execute(
                """
                UPDATE usuarios
                SET estado = NOT estado,
                    session_version = session_version + 1
                WHERE id = %s
                RETURNING estado
                """,
                (id_usuario,)
            )

            nuevo_estado = cursor.fetchone()["estado"]

    return {
        "message": "Estado global modificado",
        "estado": nuevo_estado
    }


# =====================================================
# RESTABLECER CONTRASEÑA GLOBAL
# =====================================================

@router.put("/global/{id_usuario}/reset-password")
def resetear_password_global(
    id_usuario: int,
    req: ResetPasswordRequest,
    user: User = Depends(require_global_admin)
):

    hashed_password = generar_hash(
        req.nueva_password
    )

    with DatabaseManager("Personal") as db:

        with db.get_cursor() as cursor:

            cuenta = obtener_cuenta(
                cursor,
                id_usuario
            )

            proteger_cuenta_global(cuenta)

            cursor.execute(
                """
                UPDATE usuarios
                SET "contraseña" = %s,
                    session_version = session_version + 1
                WHERE id = %s
                """,
                (hashed_password, id_usuario)
            )

    return {
        "message": "Contraseña global actualizada correctamente"
    }
