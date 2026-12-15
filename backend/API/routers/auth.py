import os
import logging
import bcrypt

from datetime import datetime, timedelta, timezone
from typing import Optional, List, Dict

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import (
    OAuth2PasswordBearer,
    OAuth2PasswordRequestForm
)
from jose import jwt, JWTError
from pydantic import ValidationError

from db.database_Manager import DatabaseManager

from db.models.user import (
    User,
    UserDB,
    UserIdentity,
    EmpresaAccess,
    MembershipVersion,
    EmpresaSelect,
    TokenPayload,
    UserInfo,
    LoginResponse
)


# =====================================================
# CONFIGURACIÓN
# =====================================================

load_dotenv()

logger = logging.getLogger(__name__)

ALGORITHM = os.getenv("ALGORITHM", "HS256")

ACCESS_TOKEN_DURATION = int(
    os.getenv("ACCESS_TOKEN_DURATION", "60")
)

SELECTION_TOKEN_DURATION = int(
    os.getenv("SELECTION_TOKEN_DURATION", "5")
)

SECRET = os.getenv("SECRET")

if (
    not SECRET
    or len(SECRET.encode("utf-8")) < 32
    or SECRET == "clave_secreta_por_defecto"
):
    raise RuntimeError(
        "La variable SECRET no está configurada correctamente"
    )

if ALGORITHM != "HS256":
    raise RuntimeError(
        "Algoritmo JWT no autorizado"
    )

if ACCESS_TOKEN_DURATION <= 0 or SELECTION_TOKEN_DURATION <= 0:
    raise RuntimeError(
        "La duración de los tokens debe ser positiva"
    )


router = APIRouter(
    prefix="/login",
    tags=["login"]
)

oauth2 = OAuth2PasswordBearer(
    tokenUrl="login"
)


# =====================================================
# EXCEPCIONES DE AUTENTICACIÓN
# =====================================================

def credentials_exception():
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciales inválidas o sesión no autorizada",
        headers={"WWW-Authenticate": "Bearer"}
    )


def empresa_exception():
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="No tiene autorización para acceder a esta empresa"
    )


# =====================================================
# CONSULTA DE IDENTIDAD GLOBAL
# =====================================================

def search_user_db(username: str) -> Optional[UserDB]:
    """
    Busca la identidad global del usuario,
    incluyendo su autorización administrativa global.
    """

    query = """
        SELECT
            id,
            usuario AS username,
            nombre AS name,
            "contraseña" AS password,
            estado,
            es_admin_global,
            session_version AS global_session_version
        FROM usuarios
        WHERE usuario = %s
            AND estado = TRUE
    """

    with DatabaseManager("Personal") as db:
        with db.get_cursor() as cursor:

            cursor.execute(query, (username,))

            result = cursor.fetchone()

    if not result:
        return None

    return UserDB(**result)


# =====================================================
# VALIDACIÓN DE CONTRASEÑA
# =====================================================

def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:

    if not plain_password or not hashed_password:
        return False

    try:
        password_bytes = plain_password.encode("utf-8")

        if len(password_bytes) > 72:
            return False

        return bcrypt.checkpw(
            password_bytes,
            hashed_password.encode("utf-8")
        )

    except (ValueError, TypeError):

        logger.warning(
            "No fue posible validar el hash de contraseña"
        )

        return False


# =====================================================
# EMPRESAS AUTORIZADAS
# =====================================================

def get_user_empresas(
    usuario_id: int
) -> List[EmpresaAccess]:
    """
    Obtiene las empresas activas y autorizadas
    para un usuario activo.
    """

    query = """
        SELECT
            ue.empresa_id,
            ue.id AS membership_id,
            ue.session_version AS company_session_version,
            e.nombre AS empresa_nombre,
            ue.rol,
            ue.estado,
            ue.id_area,
            a."Nombre del Área" AS area_name,
            ue.id_personal_admin,
            ue.id_personal_operativo,
            po."Cope" AS cope

        FROM usuario_empresas ue

        INNER JOIN empresas e
            ON e.id = ue.empresa_id

        INNER JOIN usuarios u
            ON u.id = ue.usuario_id

        LEFT JOIN areas a
            ON a.id = ue.id_area

        LEFT JOIN personal_o po
            ON po.id = ue.id_personal_operativo
            AND po.empresa_id = ue.empresa_id

        LEFT JOIN personal_admin pa
            ON pa.id = ue.id_personal_admin
            AND pa.empresa_id = ue.empresa_id

        WHERE ue.usuario_id = %s
            AND u.estado = TRUE
            AND ue.estado = TRUE
            AND e.estado = TRUE

            AND (
                ue.id_area IS NULL
                OR a."Estado" = TRUE
            )

            AND (
                ue.id_personal_operativo IS NULL
                OR po.estado = TRUE
            )

            AND (
                ue.id_personal_admin IS NULL
                OR pa.estado = TRUE
            )

        ORDER BY e.nombre
    """

    with DatabaseManager("Personal") as db:

        results = db.execute_query(
            query,
            (usuario_id,)
        )

    return [
        EmpresaAccess(**row)
        for row in results
    ]


# =====================================================
# VALIDAR EMPRESA ESPECÍFICA
# =====================================================

def get_empresa_access(
    usuario_id: int,
    empresa_id: int
) -> EmpresaAccess:

    empresas = get_user_empresas(usuario_id)

    for empresa in empresas:

        if empresa.empresa_id == empresa_id:
            return empresa

    raise empresa_exception()


# =====================================================
# VERSIONES DE SESIÓN Y AUTORIZACIÓN ORIGINAL
# =====================================================

def session_exception():
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Sesión invalidada. Inicie sesión nuevamente",
        headers={"WWW-Authenticate": "Bearer"}
    )


def snapshot_membresias(empresas: List[EmpresaAccess]) -> Dict[str, MembershipVersion]:
    # Solo se usa después de verificar las credenciales en /login.
    return {
        str(empresa.empresa_id): MembershipVersion(
            membership_id=empresa.membership_id,
            version=empresa.company_session_version
        )
        for empresa in empresas
    }


def membresia_coincide(empresa: EmpresaAccess, versiones: Dict[str, MembershipVersion]) -> bool:
    original = versiones.get(str(empresa.empresa_id))
    return (
        original is not None
        and original.membership_id == empresa.membership_id
        and original.version == empresa.company_session_version
    )


def empresas_de_sesion(empresas: List[EmpresaAccess], versiones: Dict[str, MembershipVersion]) -> List[EmpresaAccess]:
    return [empresa for empresa in empresas if membresia_coincide(empresa, versiones)]


def empresa_de_sesion(empresas: List[EmpresaAccess], empresa_id: int,
                      versiones: Dict[str, MembershipVersion]) -> EmpresaAccess:
    for empresa in empresas:
        if empresa.empresa_id == empresa_id:
            if not membresia_coincide(empresa, versiones):
                raise session_exception()
            return empresa
    raise empresa_exception()


def validar_identidad_token(identity: Optional[UserDB], token_data: TokenPayload):
    if not identity or identity.id != token_data.user_id:
        raise credentials_exception()
    if identity.global_session_version != token_data.global_session_version:
        raise session_exception()


# =====================================================
# CONSTRUIR CONTEXTO DEL USUARIO
# =====================================================

def build_user_context(
    identity: UserIdentity,
    empresa: EmpresaAccess,
    versiones: Dict[str, MembershipVersion]
) -> User:

    return User(
        id=identity.id,
        username=identity.username,
        name=identity.name,
        estado=identity.estado,

        es_admin_global=identity.es_admin_global,
        global_session_version=identity.global_session_version,
        company_session_version=empresa.company_session_version,
        membership_versions=versiones,

        empresa_id=empresa.empresa_id,
        empresa_nombre=empresa.empresa_nombre,

        rol=empresa.rol,

        id_area=empresa.id_area,
        area_name=empresa.area_name,

        id_personal_admin=empresa.id_personal_admin,
        id_personal_operativo=empresa.id_personal_operativo,

        cope=empresa.cope
    )


# =====================================================
# GENERACIÓN DE TOKENS
# =====================================================

def create_access_token(user: User) -> str:

    now = datetime.now(timezone.utc)

    expiration = now + timedelta(
        minutes=ACCESS_TOKEN_DURATION
    )

    payload = {
        "sub": user.username,
        "user_id": user.id,
        "iat": now,
        "exp": expiration,

        "token_type": "access",
        "global_session_version": user.global_session_version,
        "company_session_version": user.company_session_version,
        "membership_versions": {
            key: value.model_dump() for key, value in user.membership_versions.items()
        },

        "empresa_id": user.empresa_id,
        "empresa_nombre": user.empresa_nombre,

        "name": user.name,
        "rol": user.rol,

        "area_id": user.id_area,
        "area_name": user.area_name,
        "cope": user.cope
    }

    return jwt.encode(
        payload,
        SECRET,
        algorithm=ALGORITHM
    )


def create_selection_token(user: UserDB, versiones: Dict[str, MembershipVersion]) -> str:

    now = datetime.now(timezone.utc)

    expiration = now + timedelta(
        minutes=SELECTION_TOKEN_DURATION
    )

    payload = {
        "sub": user.username,
        "user_id": user.id,
        "iat": now,
        "exp": expiration,
        "token_type": "selection",
        "global_session_version": user.global_session_version,
        "membership_versions": {
            key: value.model_dump() for key, value in versiones.items()
        }
    }

    return jwt.encode(
        payload,
        SECRET,
        algorithm=ALGORITHM
    )


# =====================================================
# VALIDACIÓN DE TOKENS
# =====================================================

def decode_token(
    token: str,
    expected_type: str
) -> TokenPayload:

    try:

        payload = jwt.decode(
            token,
            SECRET,
            algorithms=[ALGORITHM],
            options={
                "require_exp": True,
                "require_sub": True
            }
        )

        token_data = TokenPayload(**payload)

        if token_data.token_type != expected_type:
            raise credentials_exception()

        if expected_type == "access":

            if token_data.empresa_id is None or token_data.company_session_version is None:
                raise credentials_exception()

            original = token_data.membership_versions.get(str(token_data.empresa_id))
            if original is None or original.version != token_data.company_session_version:
                raise credentials_exception()

        elif token_data.empresa_id is not None or token_data.company_session_version is not None:
            raise credentials_exception()

        return token_data

    except (JWTError, ValidationError):

        raise credentials_exception()


# =====================================================
# RESPUESTA DE AUTENTICACIÓN
# =====================================================

def build_login_response(
    user: User,
    empresas: List[EmpresaAccess]
) -> LoginResponse:

    return LoginResponse(

        requires_empresa_selection=False,

        access_token=create_access_token(user),

        token_type="bearer",

        user_info=UserInfo(
            id=user.id,
            username=user.username,
            name=user.name,
            rol=user.rol,

            es_admin_global=user.es_admin_global,

            empresa_id=user.empresa_id,
            empresa_nombre=user.empresa_nombre,

            area=user.id_area,
            area_name=user.area_name,
            cope=user.cope
        ),

        empresas=empresas
    )

# =====================================================
# ENDPOINT: INICIO DE SESIÓN
# =====================================================


@router.post(
    "",
    response_model=LoginResponse,
    response_model_exclude_none=True
)
def login(
    form: OAuth2PasswordRequestForm = Depends()
):

    user = search_user_db(form.username)

    if not user:
        raise credentials_exception()

    if not verify_password(
        form.password,
        user.password
    ):
        raise credentials_exception()

    empresas = get_user_empresas(user.id)

    if not empresas:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="El usuario no tiene empresas autorizadas"
        )

    versiones = snapshot_membresias(empresas)

    # Una sola empresa: selección automática
    if len(empresas) == 1:

        context = build_user_context(
            user,
            empresas[0],
            versiones
        )

        return build_login_response(
            context,
            empresas
        )

    # Varias empresas: solicitar selección
    return LoginResponse(
        requires_empresa_selection=True,
        selection_token=create_selection_token(user, versiones),
        empresas=empresas
    )


# =====================================================
# ENDPOINT: SELECCIONAR EMPRESA
# =====================================================

@router.post(
    "/select-company",
    response_model=LoginResponse,
    response_model_exclude_none=True
)
def select_company(
    request: EmpresaSelect,
    token: str = Depends(oauth2)
):

    token_data = decode_token(
        token,
        expected_type="selection"
    )

    user = search_user_db(token_data.sub)

    validar_identidad_token(user, token_data)
    empresas = get_user_empresas(user.id)
    empresa = empresa_de_sesion(empresas, request.empresa_id, token_data.membership_versions)
    context = build_user_context(user, empresa, token_data.membership_versions)

    return build_login_response(
        context,
        empresas_de_sesion(empresas, token_data.membership_versions)
    )


# =====================================================
# AUTENTICACIÓN DE PETICIONES
# =====================================================

def auth_user(
    token: str = Depends(oauth2)
) -> User:

    token_data = decode_token(
        token,
        expected_type="access"
    )

    identity = search_user_db(
        token_data.sub
    )

    validar_identidad_token(identity, token_data)
    empresas = get_user_empresas(identity.id)
    empresa = empresa_de_sesion(empresas, token_data.empresa_id, token_data.membership_versions)

    return build_user_context(identity, empresa, token_data.membership_versions)


def current_user(
    user: User = Depends(auth_user)
) -> User:

    if not user.estado:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario inactivo"
        )

    return user


# =====================================================
# VALIDACIÓN DE ADMINISTRADORES
# =====================================================

def require_admin(
    user: User = Depends(current_user)
) -> User:

    if user.rol != "Admin":

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requieren permisos de administrador"
        )

    return user

# =====================================================
# VALIDACIÓN DE ADMINISTRADORES GLOBALES
# =====================================================


def require_global_admin(
    user: User = Depends(current_user)
) -> User:

    if not user.es_admin_global:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Se requieren permisos de "
                "administración global"
            )
        )

    return user

# =====================================================
# ENDPOINT: CONSULTAR EMPRESAS
# =====================================================


@router.get(
    "/companies",
    response_model=List[EmpresaAccess]
)
def list_companies(
    user: User = Depends(current_user)
):

    return empresas_de_sesion(get_user_empresas(user.id), user.membership_versions)


# =====================================================
# ENDPOINT: CAMBIAR EMPRESA ACTIVA
# =====================================================

@router.post(
    "/switch-company",
    response_model=LoginResponse,
    response_model_exclude_none=True
)
def switch_company(
    request: EmpresaSelect,
    user: User = Depends(current_user)
):

    identity = search_user_db(
        user.username
    )

    if not identity or identity.id != user.id:
        raise credentials_exception()
    if identity.global_session_version != user.global_session_version:
        raise session_exception()

    empresas = get_user_empresas(identity.id)
    # Revalidar origen y destino. Nunca regenerar la captura original de versiones.
    empresa_de_sesion(empresas, user.empresa_id, user.membership_versions)
    empresa = empresa_de_sesion(empresas, request.empresa_id, user.membership_versions)
    context = build_user_context(identity, empresa, user.membership_versions)

    return build_login_response(
        context,
        empresas_de_sesion(empresas, user.membership_versions)
    )


# =====================================================
# ENDPOINT: USUARIO AUTENTICADO
# =====================================================

@router.get(
    "/me",
    response_model=User
)
def me(
    user: User = Depends(current_user)
):

    return user
