from typing import Optional, List, Literal, Dict

from pydantic import BaseModel, Field, ConfigDict


# =====================================================
# IDENTIDAD GLOBAL DEL USUARIO
# =====================================================

class UserIdentity(BaseModel):
    """Identidad global de una cuenta de usuario."""

    id: int
    username: str
    name: str
    estado: bool
    es_admin_global: bool = False
    global_session_version: int = Field(gt=0, strict=True, exclude=True, repr=False)


# =====================================================
# USUARIO INTERNO DE BASE DE DATOS
# =====================================================

class UserDB(UserIdentity):
    """Usuario con contraseña hasheada para uso interno."""

    password: str = Field(
        exclude=True,
        repr=False
    )


# =====================================================
# AUTORIZACIÓN EMPRESARIAL
# =====================================================

class EmpresaAccess(BaseModel):
    """Autorización de un usuario dentro de una empresa."""

    empresa_id: int
    empresa_nombre: str
    membership_id: int = Field(gt=0, strict=True, exclude=True, repr=False)
    company_session_version: int = Field(gt=0, strict=True, exclude=True, repr=False)

    rol: str
    estado: bool

    id_area: Optional[int] = None
    area_name: Optional[str] = None

    id_personal_admin: Optional[int] = None
    id_personal_operativo: Optional[int] = None

    cope: Optional[str] = None


# Versiones autorizadas en el inicio de sesión (no se amplían al cambiar de empresa).
class MembershipVersion(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    membership_id: int = Field(gt=0, strict=True)
    version: int = Field(gt=0, strict=True)


# =====================================================
# USUARIO AUTENTICADO
# =====================================================

class User(UserIdentity):
    """Contexto de un usuario con una empresa activa."""

    empresa_id: int
    empresa_nombre: str
    company_session_version: int = Field(gt=0, strict=True, exclude=True, repr=False)
    membership_versions: Dict[str, MembershipVersion] = Field(
        min_length=1, exclude=True, repr=False
    )

    rol: str

    id_area: Optional[int] = None
    area_name: Optional[str] = None

    id_personal_admin: Optional[int] = None
    id_personal_operativo: Optional[int] = None

    cope: Optional[str] = None
    es_admin_global: bool = False


# =====================================================
# INFORMACIÓN DEL TOKEN JWT
# =====================================================

class TokenPayload(BaseModel):
    """Información contenida en un token JWT."""

    sub: str
    user_id: int = Field(gt=0)
    exp: int

    token_type: Literal["access", "selection"]

    empresa_id: Optional[int] = Field(default=None, gt=0, strict=True)
    global_session_version: int = Field(gt=0, strict=True)
    company_session_version: Optional[int] = Field(default=None, gt=0, strict=True)
    membership_versions: Dict[str, MembershipVersion] = Field(min_length=1)


# =====================================================
# SELECCIÓN DE EMPRESA
# =====================================================

class EmpresaSelect(BaseModel):
    """Solicitud de selección de empresa."""

    empresa_id: int = Field(gt=0)


# =====================================================
# INFORMACIÓN PARA LAS APLICACIONES CLIENTE
# =====================================================

class UserInfo(BaseModel):
    """Información pública de la sesión autenticada."""

    id: int
    username: str
    name: str
    rol: str

    empresa_id: int
    empresa_nombre: str

    area: Optional[int] = None
    area_name: Optional[str] = None
    cope: Optional[str] = None
    es_admin_global: bool = False


# =====================================================
# RESPUESTA DEL LOGIN
# =====================================================

class LoginResponse(BaseModel):
    """Respuesta de autenticación."""

    requires_empresa_selection: bool = False

    access_token: Optional[str] = None
    selection_token: Optional[str] = None

    token_type: str = "bearer"

    user_info: Optional[UserInfo] = None

    empresas: List[EmpresaAccess] = Field(
        default_factory=list
    )
