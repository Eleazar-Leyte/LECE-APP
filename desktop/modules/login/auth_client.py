"""Cliente de autenticación Desktop para el contrato multiempresa de FastAPI."""

import requests
import base64
import json
import time


class AuthError(Exception):
    """Error seguro para mostrar al usuario, sin datos de la petición."""
    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.status_code = status_code


class SessionInvalidError(AuthError):
    """El contexto activo no coincide con la sesión validada."""


class SessionContext(dict):
    """Diccionario compatible con los controladores; propietario fuera de las claves."""
    def __init__(self, data, owner):
        super().__init__(data)
        self.owner = owner

    def invalidate(self):
        self.pop("access_token", None)
        self.pop("empresas", None)



class BearerAuth(requests.auth.AuthBase):
    """Autenticación explícita: evita que netrc sustituya el Bearer."""
    def __init__(self, token):
        self._token = token

    def __call__(self, request):
        request.headers["Authorization"] = f"Bearer {self._token}"
        return request


def safe_http_error(response, stage):
    """Identifica solo mensajes conocidos; nunca reproduce cuerpos arbitrarios."""
    status = response.status_code
    try:
        detail = response.json().get("detail")
    except (ValueError, AttributeError):
        detail = None
    if status == 401:
        if detail in ("Not authenticated", "Not authenticated."):
            reason = "El servidor no recibió un Bearer válido."
        elif detail == "Sesión invalidada. Inicie sesión nuevamente":
            reason = "La sesión fue invalidada por el servidor."
        elif detail == "Credenciales inválidas o sesión no autorizada":
            reason = "El servidor rechazó las credenciales o el token."
        else:
            reason = "Autenticación rechazada por el servidor."
        return f"{stage}: HTTP 401. {reason} Inicia sesión nuevamente."
    if status == 403:
        return f"{stage}: HTTP 403. No tienes autorización para esta operación."
    if status == 422:
        return f"{stage}: HTTP 422. Los datos enviados no son válidos."
    if status == 429:
        return f"{stage}: HTTP 429. Demasiadas solicitudes."
    if status >= 500:
        return f"{stage}: HTTP {status}. Servidor no disponible temporalmente."
    return f"{stage}: HTTP {status}. Respuesta inesperada del servidor."


class AuthClient:
    def __init__(self, base_url, post=None, get=None):
        self.base_url = base_url.strip().rstrip("/")
        self._post = post if post is not None else requests.post
        self._get = get if get is not None else requests.get

    def _request(self, path, *, data=None, json=None, token=None, method="POST", stage="Login", expect_list=False):
        kwargs = {"timeout": (5, 15), "allow_redirects": False}
        if data is not None:
            kwargs["data"] = data
        if json is not None:
            kwargs["json"] = json
        if token is not None:
            kwargs["auth"] = BearerAuth(token)
        try:
            send = self._get if method == "GET" else self._post
            response = send(f"{self.base_url}{path}", **kwargs)
        except requests.exceptions.Timeout:
            raise AuthError("El servidor tardó en responder. Intenta nuevamente.") from None
        except requests.exceptions.ConnectionError:
            raise AuthError("No se pudo conectar con el servidor.") from None
        except requests.exceptions.RequestException:
            raise AuthError("No se pudo completar la solicitud de autenticación.") from None

        if response.status_code != 200:
            raise AuthError(safe_http_error(response, stage), response.status_code)

        try:
            payload = response.json()
        except ValueError:
            raise AuthError("El servidor devolvió una respuesta no válida.") from None
        if expect_list:
            if not isinstance(payload, list):
                raise AuthError("La lista de empresas no tiene el formato esperado.")
            return payload
        if not isinstance(payload, dict) or (method == "POST" and type(payload.get("requires_empresa_selection")) is not bool):
            raise AuthError("La respuesta de autenticación no tiene el formato esperado.")
        return payload

    def login(self, username, password):
        return self._request("/login", data={
            "username": username, "password": password, "grant_type": "password"
        })

    def select_company(self, selection_token, empresa_id):
        if not _nonempty_text(selection_token) or not _positive_id(empresa_id):
            raise AuthError("La selección empresarial no es válida.")
        return self._request("/login/select-company", json={"empresa_id": empresa_id},
                             token=selection_token, stage="Selección empresarial")

    def _context_token(self, context):
        if (not _nonempty_text(context.get("access_token"))
                or context.get("api_base_url", self.base_url) != self.base_url):
            raise SessionInvalidError("La sesión local no es válida.")
        return context["access_token"]

    def list_companies(self, context):
        companies = self._request("/login/companies", token=self._context_token(context),
                                  method="GET", stage="Consulta de empresas", expect_list=True)
        return _companies({"empresas": companies})

    def switch_company(self, context, empresa_id):
        if not _positive_id(empresa_id) or empresa_id == context.get("empresa_id"):
            raise AuthError("Selecciona una empresa diferente y válida.")
        data = self._request("/login/switch-company", json={"empresa_id": empresa_id},
                             token=self._context_token(context), stage="Cambio de empresa")
        candidate = build_session(data, empresa_id)
        if (candidate["id"], candidate["username"]) != (context["id"], context["username"]):
            raise AuthError("El cambio de empresa devolvió una identidad distinta.")
        self.verify_session(candidate)
        return candidate

    def verify_session(self, context):
        info = self._request("/login/me", token=self._context_token(context),
                             method="GET", stage="Verificación de sesión")
        for field in ("id", "username", "rol", "empresa_id", "es_admin_global", "id_area"):
            if field not in info or info[field] != context[field]:
                raise SessionInvalidError("La sesión verificada no coincide con el contexto recibido.")
        context["api_base_url"] = self.base_url
        return context


def token_expired_for_ui(token, now=None):
    """Lectura de exp exclusivamente para UX; no valida firmas ni autoriza acceso."""
    try:
        part = token.split(".")[1]
        payload = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
        exp = payload.get("exp")
        return type(exp) in (int, float) and (time.time() if now is None else now) >= exp
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        return False


def _positive_id(value):
    return type(value) is int and value > 0


def _nonempty_text(value):
    return isinstance(value, str) and bool(value.strip())


def _companies(payload):
    companies = payload.get("empresas")
    if not isinstance(companies, list) or not companies:
        raise AuthError("No se encontraron empresas autorizadas en la sesión.")
    result = []
    seen = set()
    for company in companies:
        if (not isinstance(company, dict)
                or not _positive_id(company.get("empresa_id"))
                or not _nonempty_text(company.get("empresa_nombre"))
                or not _nonempty_text(company.get("rol"))
                or company.get("estado") is not True
                or company["empresa_id"] in seen):
            raise AuthError("La lista de empresas autorizadas no es válida.")
        seen.add(company["empresa_id"])
        # Conservar solamente los campos públicos necesarios para Desktop.
        result.append({key: company.get(key) for key in (
            "empresa_id", "empresa_nombre", "rol", "estado", "id_area", "area_name",
            "id_personal_admin", "id_personal_operativo", "cope"
        )})
    return result


def selection_options(payload):
    """Devuelve el token temporal y las empresas; nunca crea una sesión de acceso."""
    if (payload.get("requires_empresa_selection") is not True
            or not _nonempty_text(payload.get("selection_token"))
            or payload.get("access_token") is not None
            or payload.get("user_info") is not None):
        raise AuthError("La respuesta de selección empresarial no es válida.")
    companies = _companies(payload)
    if len(companies) < 2:
        raise AuthError("La selección empresarial requiere más de una empresa autorizada.")
    return payload["selection_token"], companies


def build_session(payload, expected_company=None):
    """Conserva las claves anteriores y agrega el contexto empresarial real."""
    info = payload.get("user_info")
    if (payload.get("requires_empresa_selection") is not False
            or not _nonempty_text(payload.get("access_token"))
            or payload.get("selection_token") is not None
            or not isinstance(info, dict)
            or not _positive_id(info.get("id"))
            or not _positive_id(info.get("empresa_id"))
            or not all(_nonempty_text(info.get(k)) for k in (
                "username", "name", "rol", "empresa_nombre"))
            or type(info.get("es_admin_global")) is not bool):
        raise AuthError("La sesión de acceso recibida no es válida.")

    company_id = info["empresa_id"]
    if expected_company is not None and company_id != expected_company:
        raise AuthError("El servidor devolvió una empresa distinta a la seleccionada.")
    companies = _companies(payload)
    current = next((c for c in companies if c["empresa_id"] == company_id), None)
    if current is None or current["rol"] != info["rol"] or current["empresa_nombre"] != info["empresa_nombre"]:
        raise AuthError("La empresa activa no coincide con las autorizaciones recibidas.")

    area = info.get("area")
    if area is not None and not _positive_id(area):
        raise AuthError("El área de la sesión no es válida.")
    if current["id_area"] != area:
        raise AuthError("El área de la sesión no coincide con la membresía activa.")
    area_name = info.get("area_name")
    if not _nonempty_text(area_name):
        area_name = f"Área {area}" if area is not None else "Sin área asignada"

    return {
        "id": info["id"], "username": info["username"], "name": info["name"],
        "rol": info["rol"], "area": area, "id_area": area,
        "area_name": area_name, "cope": info.get("cope"),
        "empresa_id": company_id, "empresa_nombre": info["empresa_nombre"],
        "es_admin_global": info["es_admin_global"],
        "id_personal_admin": current["id_personal_admin"],
        "id_personal_operativo": current["id_personal_operativo"],
        "access_token": payload["access_token"], "empresas": companies,
    }
