"""Cliente y validación de personal operativo, independientes de Qt."""
import requests
from desktop.modules.login.auth_client import BearerAuth, AuthClient, AuthError, SessionInvalidError

FIELDS = {
    "apellido_paterno": ("Apellido Paterno", 50, True),
    "apellido_materno": ("Apellido Materno", 50, True),
    "nombre": ("Nombre (s)", 100, True),
    "expediente_tecnico_cobre": ("Expediente Técnico Cobre", 50, False),
    "expediente_tecnico_fo": ("Expediente Técnico F.O.", 50, False),
    "nss": ("N.S.S.", 20, True),
    "rfc": ("R.F.C.", 20, True),
    "direccion": ("Dirección", None, False),
    "cope": ("Cope", 50, True),
}
EXCEL_COLUMNS = {**{v[0]: k for k, v in FIELDS.items()}, "id_area": "id_area", "id_puesto": "id_puesto"}


def positive_id(value):
    if type(value) is int and value > 0:
        return value
    if isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 10:
        ident = int(value)
        if ident > 0:
            return ident
    raise ValueError("Identificador inválido.")


def validate_record(raw, catalogs):
    result = {}
    for key, (label, limit, required) in FIELDS.items():
        value = raw.get(key)
        if value is None:
            value = ""
        if not isinstance(value, str):
            raise ValueError(f"{label}: debe ser texto.")
        value = value.strip()
        if required and not value:
            raise ValueError(f"{label}: campo obligatorio.")
        if limit is not None and len(value) > limit:
            raise ValueError(f"{label}: máximo {limit} caracteres.")
        result[key] = value if value else None
    for key, label in (("id_area", "Área"), ("id_puesto", "Puesto")):
        try:
            result[key] = positive_id(raw.get(key))
        except ValueError:
            raise ValueError(f"{label}: selecciona una opción válida.") from None
    if result["id_area"] not in catalogs["areas"]:
        raise ValueError("Área no autorizada en el catálogo actual.")
    if result["id_puesto"] not in catalogs["puestos"]:
        raise ValueError("Puesto operativo no disponible.")
    if result["cope"] not in catalogs["copes"].get(result["id_area"], []):
        raise ValueError("COPE no disponible para el área seleccionada.")
    return result


class PersonalClient:
    def __init__(self, context, send=None):
        self.context = dict(context)
        self.send = send or requests.request
        self.base = self.context.get("api_base_url", "").rstrip("/")
        if not self.base or not self.context.get("access_token"):
            raise SessionInvalidError("La sesión local no es válida.")

    def request(self, method, path, **kwargs):
        try:
            response = self.send(method, self.base + path, auth=BearerAuth(self.context["access_token"]),
                                 timeout=(5, 25), allow_redirects=False, **kwargs)
        except requests.RequestException:
            # No reintentar escrituras automáticamente: podrían haberse aplicado.
            message = "No se pudo completar la comunicación."
            if method != "GET":
                message += " Comprueba los registros antes de volver a guardar."
            raise AuthError(message) from None
        code = response.status_code
        if code == 401:
            raise SessionInvalidError("La sesión expiró o fue invalidada. Inicia sesión nuevamente.", 401)
        if code == 403:
            # Un 403 territorial no invalida necesariamente el inicio de sesión.
            try:
                AuthClient(self.base).verify_session(dict(self.context))
            except AuthError as exc:
                if isinstance(exc, SessionInvalidError) or exc.status_code in (401, 403):
                    raise SessionInvalidError("La sesión ya no está autorizada.", 403) from None
            raise AuthError("Operación no autorizada para tu empresa, rol o área.", 403)
        if code not in (200, 201):
            messages = {400: "Revisa los datos y catálogos seleccionados.", 404: "El registro no está disponible.",
                        409: "Conflicto con un registro existente o una vinculación laboral.",
                        422: "Los datos no cumplen los requisitos del servidor."}
            raise AuthError(f"HTTP {code}. {messages.get(code, 'No se pudo completar la operación.')}", code)
        try:
            return response.json()
        except ValueError:
            raise AuthError("Respuesta no válida del servidor. Comprueba el resultado antes de repetir la operación.") from None

    def _list(self, path, **kwargs):
        result = self.request("GET", path, **kwargs)
        if not isinstance(result, list) or any(not isinstance(row, dict) for row in result):
            raise AuthError("El catálogo o listado recibido no es válido.")
        return result

    def catalogs(self):
        areas = {r["id"]: r["nombre"] for r in self._list("/personal/areas")}
        puestos = {r["id"]: r["nombre"] for r in self._list("/personal/puestos", params={"tipo": "Operativo"})}
        copes = {a: [r["cope"] for r in self._list(f"/personal/areas/{a}/copes")] for a in areas}
        return dict(areas=areas, puestos=puestos, copes=copes)

    def records(self, area, cope, inactive=False):
        rows = self._list("/personal/", params={"area_id": area, "cope": cope, "incluir_inactivos": inactive})
        if any(r.get("empresa_id") != self.context["empresa_id"] or r.get("id_area") != area or r.get("cope") != cope for r in rows):
            raise AuthError("El listado no corresponde al contexto empresarial solicitado.")
        return rows

    def detail(self, ident):
        row = self.request("GET", f"/personal/operativo/{positive_id(ident)}")
        if not isinstance(row, dict) or row.get("empresa_id") != self.context["empresa_id"] or row.get("id") != ident:
            raise AuthError("El registro recibido no corresponde a la sesión.")
        return row

    def save(self, record, ident=None):
        if ident is None:
            return self.request("POST", "/personal/", json=record)
        return self.request("PUT", f"/personal/operativo/{positive_id(ident)}", json=record)

    def set_status(self, ident, active):
        return self.request("PATCH", f"/personal/operativo/{positive_id(ident)}/estado", json={"estado": active})

    def import_records(self, rows):
        return self.request("POST", "/personal/importar-excel", json=rows)


def read_excel(path, catalogs):
    from openpyxl import load_workbook
    book = load_workbook(path, read_only=True, data_only=False)
    try:
        rows = book.active.iter_rows()
        headers = [str(c.value).strip() if c.value is not None else "" for c in next(rows, ())]
        required = {v[0] for v in FIELDS.values() if v[2]} | {"id_area", "id_puesto"}
        if not required.issubset(headers) or len([x for x in headers if x]) != len(set(x for x in headers if x)):
            raise ValueError("La plantilla tiene columnas obligatorias ausentes o duplicadas. Descarga la plantilla nueva.")
        result = []
        for index, cells in enumerate(rows, 2):
            if all(c.value is None or c.value == "" for c in cells):
                continue
            raw = {}
            try:
                for header, cell in zip(headers, cells):
                    if header not in EXCEL_COLUMNS:
                        continue
                    if cell.data_type == "f":
                        raise ValueError(f"{header}: no se admiten fórmulas.")
                    raw[EXCEL_COLUMNS[header]] = cell.value
                result.append(validate_record(raw, catalogs))
            except ValueError as exc:
                raise ValueError(f"Fila {index}: {exc}") from None
        if not result:
            raise ValueError("El archivo no contiene registros.")
        return result
    finally:
        book.close()


def write_excel(path, rows, template=False):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    book = Workbook()
    sheet = book.active
    sheet.title = "Personal operativo"
    columns = list(EXCEL_COLUMNS)
    if not template:
        columns = ["id", "estado"] + columns
    sheet.append(columns)
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="356B28")
        sheet.column_dimensions[cell.column_letter].width = max(16, len(str(cell.value)) + 3)
    for row in rows:
        sheet.append([row.get(EXCEL_COLUMNS.get(col, col)) for col in columns])
        for cell in sheet[sheet.max_row]:
            if isinstance(cell.value, str):
                # Evitar interpretación de texto como fórmula al exportar.
                cell.data_type = "s"
    if template:
        for index, col in enumerate(columns, 1):
            if col not in ("id_area", "id_puesto"):
                from openpyxl.utils import get_column_letter
                sheet.column_dimensions[get_column_letter(index)].number_format = "@"
                for r in range(2, 102):
                    sheet.cell(r, index).number_format = "@"
    sheet.freeze_panes = "A2"
    book.save(path)
    book.close()
