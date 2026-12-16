"""Pruebas del cliente Desktop sin Qt ni acceso a bases de datos."""
import copy
import unittest
from unittest.mock import Mock, patch

import requests
from desktop.modules.login.auth_client import AuthClient, AuthError, BearerAuth, build_session, selection_options


def company(ident=1, role="Admin", area=None):
    return {"empresa_id": ident, "empresa_nombre": "TEICO" if ident == 1 else "LECE Comunicaciones",
            "rol": role, "estado": True, "id_area": area, "area_name": "Oaxaca" if area else None,
            "id_personal_operativo": 5 if role == "Personal Técnico" else None,
            "cope": "CT PEC" if role == "Personal Técnico" else None}


def access(ident=1, role="Admin", area=None, global_admin=True):
    c = company(ident, role, area)
    info = {"id": 7, "username": "prueba", "name": "Usuario de prueba", "rol": role,
            "empresa_id": ident, "empresa_nombre": c["empresa_nombre"], "es_admin_global": global_admin}
    if area is not None:
        info.update(area=area, area_name="Oaxaca", cope=c["cope"])
    return {"requires_empresa_selection": False, "access_token": "token-acceso-ficticio",
            "token_type": "bearer", "user_info": info, "empresas": [c]}


def selection():
    return {"requires_empresa_selection": True, "selection_token": "token-seleccion-ficticio",
            "token_type": "bearer", "empresas": [company(), company(2)]}


def response(payload, status=200):
    r = Mock(status_code=status)
    r.json.return_value = payload
    return r


class AuthClientTests(unittest.TestCase):
    def setUp(self):
        self.post = Mock()
        self.client = AuthClient("http://127.0.0.1:8000/", post=self.post)

    def test_single_company_preserves_context(self):
        self.post.return_value = response(access(role="Personal Técnico", area=1, global_admin=False))
        context = build_session(self.client.login("prueba", "clave-ficticia"))
        self.assertEqual(context["area"], 1)
        self.assertEqual(context["id_area"], 1)
        self.assertEqual(context["id_personal_operativo"], 5)
        self.assertEqual(context["cope"], "CT PEC")
        self.assertFalse(context["es_admin_global"])
        self.assertNotIn("password", context)
        self.post.assert_called_once_with("http://127.0.0.1:8000/login",
            data={"username": "prueba", "password": "clave-ficticia", "grant_type": "password"},
            timeout=(5, 15), allow_redirects=False)

    def test_admin_without_area(self):
        context = build_session(access())
        self.assertIsNone(context["area"])
        self.assertEqual(context["area_name"], "Sin área asignada")
        self.assertTrue(context["es_admin_global"])

    def test_multi_company_selection(self):
        self.post.side_effect = [response(selection()), response(access(2, global_admin=False))]
        token, companies = selection_options(self.client.login("prueba", "clave-ficticia"))
        self.assertEqual([c["empresa_id"] for c in companies], [1, 2])
        context = build_session(self.client.select_company(token, 2), 2)
        self.assertEqual(context["empresa_id"], 2)
        self.assertFalse(context["es_admin_global"])
        self.assertNotIn("selection_token", context)
        args, kwargs = self.post.call_args
        self.assertEqual(args[0], "http://127.0.0.1:8000/login/select-company")
        self.assertEqual(kwargs["json"], {"empresa_id": 2})
        self.assertEqual(kwargs["timeout"], (5, 15))
        self.assertFalse(kwargs["allow_redirects"])
        prepared = requests.Request("POST", args[0], auth=kwargs["auth"]).prepare()
        self.assertEqual(prepared.headers["Authorization"], "Bearer token-seleccion-ficticio")

    def test_selection_token_is_not_access_token(self):
        with self.assertRaises(AuthError):
            build_session(selection())

    def test_inactive_duplicate_or_missing_companies(self):
        for companies in ([], [company(), company()], [dict(company(), estado=False), company(2)]):
            with self.subTest(companies=companies):
                payload = dict(selection(), empresas=companies)
                with self.assertRaises(AuthError):
                    selection_options(payload)

    def test_reject_wrong_company_and_inconsistent_membership(self):
        with self.assertRaises(AuthError):
            build_session(access(1), 2)
        payload = access()
        payload["empresas"][0]["rol"] = "Personal Técnico"
        with self.assertRaises(AuthError):
            build_session(payload)

    def test_missing_or_invalid_access_fields(self):
        for field in ("access_token", "user_info", "empresas", "requires_empresa_selection"):
            payload = copy.deepcopy(access())
            del payload[field]
            with self.subTest(field=field), self.assertRaises(AuthError):
                build_session(payload)

    def test_network_errors(self):
        for exc in (requests.Timeout, requests.ConnectionError, requests.RequestException):
            self.post.side_effect = exc("secreto-ficticio")
            with self.subTest(exc=exc), self.assertRaises(AuthError) as error:
                self.client.login("prueba", "clave-ficticia")
            self.assertNotIn("secreto-ficticio", str(error.exception))

    def test_http_errors_are_safe(self):
        for status in (301, 401, 403, 422, 429, 500, 503):
            self.post.return_value = response({"detail": "secreto-ficticio"}, status)
            with self.subTest(status=status), self.assertRaises(AuthError) as error:
                self.client.login("prueba", "clave-ficticia")
            self.assertNotIn("secreto-ficticio", str(error.exception))
        self.post.return_value = response({}, 401)
        with self.assertRaisesRegex(AuthError, "Selección empresarial: HTTP 401"):
            self.client.select_company("token-ficticio", 1)

    def test_invalid_json_and_shape(self):
        r = response({})
        r.json.side_effect = ValueError("texto no válido")
        self.post.return_value = r
        with self.assertRaises(AuthError):
            self.client.login("prueba", "clave-ficticia")
        self.post.return_value = response({"requires_empresa_selection": "false"})
        with self.assertRaises(AuthError):
            self.client.login("prueba", "clave-ficticia")


    def test_explicit_bearer_not_overwritten_by_netrc(self):
        with patch("requests.sessions.get_netrc_auth", return_value=("fake", "fake")) as netrc:
            with requests.Session() as session:
                prepared = session.prepare_request(requests.Request(
                    "GET", "http://127.0.0.1:8000/login/me", auth=BearerAuth("fake-token")))
        netrc.assert_not_called()
        self.assertEqual(prepared.headers["Authorization"], "Bearer fake-token")

    def test_verify_session_pins_base_and_checks_access_token(self):
        context = build_session(access())
        get = Mock(return_value=response({k: context[k] for k in (
            "id", "username", "rol", "empresa_id", "es_admin_global", "id_area")}))
        self.client._get = get
        self.client.verify_session(context)
        self.assertEqual(context["api_base_url"], "http://127.0.0.1:8000")
        args, kwargs = get.call_args
        self.assertEqual(args[0], "http://127.0.0.1:8000/login/me")
        self.assertEqual(requests.Request("GET", args[0], auth=kwargs["auth"]).prepare().headers["Authorization"], "Bearer token-acceso-ficticio")

    def test_verify_session_denies_mismatch_or_401(self):
        context = build_session(access())
        self.client._get = Mock(return_value=response({"detail": "Sesión invalidada. Inicie sesión nuevamente"}, 401))
        with self.assertRaisesRegex(AuthError, "HTTP 401.*invalidada"):
            self.client.verify_session(context)
        self.assertNotIn("api_base_url", context)
        self.client._get.return_value = response({"id": 99})
        with self.assertRaises(AuthError):
            self.client.verify_session(context)


if __name__ == "__main__":
    unittest.main()
