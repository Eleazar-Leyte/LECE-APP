"""Pruebas de regresión sin PostgreSQL: ejecutar desde backend/API.
Usan FastAPI y python-jose reales; las lecturas y escrituras de BD se simulan.
"""
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from jose import jwt

# Configuración exclusivamente para pruebas, sin utilizar la clave del servidor.
with patch.dict(os.environ, {
    "SECRET": "test-only-not-for-production-0123456789abcdef",
    "ALGORITHM": "HS256", "ACCESS_TOKEN_DURATION": "60",
    "SELECTION_TOKEN_DURATION": "5",
}):
    from routers import auth, users, personal
from db.models.user import UserDB, EmpresaAccess


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.identity = UserDB(id=10, username="test", name="Ficticio", estado=True,
                               es_admin_global=True, password="simulado", global_session_version=1)
        self.empresas = [self.empresa(1, 15), self.empresa(2, 16)]
        self.addCleanup(patch.stopall)
        patch.object(auth, "search_user_db", side_effect=lambda _: self.identity).start()
        patch.object(auth, "get_user_empresas", side_effect=lambda _: self.empresas).start()
        patch.object(auth, "verify_password", return_value=True).start()
        app = FastAPI()
        app.include_router(auth.router)
        app.include_router(users.router)
        app.include_router(personal.router)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    @staticmethod
    def empresa(id_, membership, version=1):
        return EmpresaAccess(empresa_id=id_, empresa_nombre=f"Empresa {id_}",
                             rol="Admin", estado=True, membership_id=membership,
                             company_session_version=version)

    @staticmethod
    def headers(token):
        return {"Authorization": f"Bearer {token}"}

    def login(self):
        r = self.client.post("/login", data={"username": "test", "password": "ficticia"})
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    def select(self, token, empresa):
        return self.client.post("/login/select-company", headers=self.headers(token),
                                json={"empresa_id": empresa})

    def switch(self, token, empresa):
        return self.client.post("/login/switch-company", headers=self.headers(token),
                                json={"empresa_id": empresa})

    def me(self, token):
        return self.client.get("/login/me", headers=self.headers(token))

    def tokens(self):
        selection = self.login()["selection_token"]
        access = self.select(selection, 1).json()["access_token"]
        return selection, access

    def test_public_contract_and_single_company(self):
        self.empresas = self.empresas[:1]
        response = self.login()
        self.assertFalse(response["requires_empresa_selection"])
        self.assertNotIn("selection_token", response)
        self.assertEqual(response["user_info"]["empresa_id"], 1)
        forbidden = {"global_session_version", "company_session_version", "membership_versions", "membership_id", "password"}
        self.assertFalse(forbidden & response["empresas"][0].keys())
        self.assertFalse(forbidden & response["user_info"].keys())
        me = self.me(response["access_token"])
        self.assertEqual(me.status_code, 200)
        self.assertFalse(forbidden & me.json().keys())
        self.assertEqual(me.json()["empresa_id"], 1)

    def test_global_reset_blocks_access_and_selection(self):
        selection, teico = self.tokens()
        lece = self.switch(teico, 2).json()["access_token"]
        self.identity.global_session_version = 2
        self.assertEqual(self.me(teico).status_code, 401)
        self.assertEqual(self.me(lece).status_code, 401)
        self.assertEqual(self.select(selection, 2).status_code, 401)
        self.assertEqual(self.switch(teico, 2).status_code, 401)
        _, nuevo = self.tokens()
        self.assertEqual(self.me(nuevo).status_code, 200)

    def test_company_revocation_does_not_revoke_other_company(self):
        selection, teico = self.tokens()
        lece = self.switch(teico, 2).json()["access_token"]
        self.empresas = [self.empresas[1]]  # baja en empresa 1
        self.assertEqual(self.me(teico).status_code, 403)
        self.assertEqual(self.me(lece).status_code, 200)
        self.empresas.insert(0, self.empresa(1, 15, 2))  # reactivación
        self.assertEqual(self.me(teico).status_code, 401)
        self.assertEqual(self.me(lece).status_code, 200)
        self.assertEqual(self.switch(lece, 1).status_code, 401)
        self.assertEqual(self.select(selection, 1).status_code, 401)
        self.assertEqual(self.select(selection, 2).status_code, 200)
        r = self.client.get("/login/companies", headers=self.headers(lece))
        self.assertEqual([e["empresa_id"] for e in r.json()], [2])
        _, nuevo = self.tokens()
        self.assertEqual(self.me(nuevo).status_code, 200)

    def test_new_membership_needs_fresh_login(self):
        self.empresas = self.empresas[:1]
        old = self.login()["access_token"]
        self.empresas.append(self.empresa(2, 16))
        self.assertEqual(self.me(old).status_code, 200)
        self.assertEqual(self.switch(old, 2).status_code, 401)
        _, fresh = self.tokens()
        self.assertEqual(self.switch(fresh, 2).status_code, 200)

    def test_recreated_membership_id_invalidates_old_tokens(self):
        selection, teico = self.tokens()
        self.empresas[0] = self.empresa(1, 999)
        self.assertEqual(self.me(teico).status_code, 401)
        self.assertEqual(self.select(selection, 1).status_code, 401)

    def test_switch_preserves_original_snapshot(self):
        selection, teico = self.tokens()
        lece = self.switch(teico, 2).json()["access_token"]
        back = self.switch(lece, 1).json()["access_token"]
        original = auth.decode_token(teico, "access")
        self.assertEqual(auth.decode_token(back, "access").membership_versions, original.membership_versions)
        self.assertEqual(self.me(selection).status_code, 401)
        self.assertEqual(self.select(teico, 2).status_code, 401)

    def test_legacy_expired_and_inconsistent_tokens_rejected(self):
        _, access = self.tokens()
        payload = jwt.decode(access, auth.SECRET, algorithms=[auth.ALGORITHM])
        for missing in ("global_session_version", "company_session_version", "membership_versions"):
            broken = dict(payload)
            broken.pop(missing)
            self.assertEqual(self.me(jwt.encode(broken, auth.SECRET, algorithm=auth.ALGORITHM)).status_code, 401)
        broken = dict(payload, company_session_version=99)
        self.assertEqual(self.me(jwt.encode(broken, auth.SECRET, algorithm=auth.ALGORITHM)).status_code, 401)
        broken = dict(payload, exp=datetime.now(timezone.utc)-timedelta(minutes=1))
        self.assertEqual(self.me(jwt.encode(broken, auth.SECRET, algorithm=auth.ALGORITHM)).status_code, 401)
        self.assertEqual(self.me("not-a-token").status_code, 401)

    def test_no_authorization_and_inactive_identity(self):
        _, access = self.tokens()
        self.assertEqual(self.switch(access, 999).status_code, 403)
        self.identity = None
        self.assertEqual(self.me(access).status_code, 401)

    def test_nss_rfc_required_and_routes_present(self):
        self.assertTrue(personal.PersonalCreate.model_fields["nss"].is_required())
        self.assertTrue(personal.PersonalCreate.model_fields["rfc"].is_required())
        self.assertEqual(len(auth.router.routes), 5)
        self.assertEqual(len(personal.router.routes), 20)

    def test_personal_revocation_sql_scoped_and_only_on_baja(self):
        _, token = self.tokens()
        user = auth.auth_user(token)
        for clase, field in [("operativo", "id_personal_operativo"), ("admin", "id_personal_admin")]:
            for old, new in [(True, False), (False, True), (False, False), (True, True)]:
                cursor = MagicMock()
                anterior = {"id": 5, "estado": old, "id_area": 1, "id_puesto": None, "cope": "CT PEC"}
                result = {"id": 5, "estado": new}
                cursor.fetchone.return_value = result
                with patch.object(personal, "DatabaseManager") as db, \
                     patch.object(personal, "obtener_registro", return_value=anterior), \
                     patch.object(personal, "proteger_personal_vinculado"), \
                     patch.object(personal, "validar_area"), patch.object(personal, "validar_cope"):
                    db.return_value.__enter__.return_value.get_cursor.return_value.__enter__.return_value = cursor
                    self.assertEqual(personal.cambiar_estado(clase, 5, new, user), result)
                revocations = [c.args for c in cursor.execute.call_args_list if "session_version" in c.args[0]]
                self.assertEqual(len(revocations), int(old and not new))
                if revocations:
                    self.assertIn(field, revocations[0][0])
                    self.assertEqual(revocations[0][1], (1, 5))

    def test_user_mutations_increment_versions_in_same_sql(self):
        _, token = self.tokens()
        user = auth.auth_user(token)
        for fn, args, table in [
            (users.resetear_password, (11, users.ResetPasswordRequest(nueva_password="ficticia123"), user), "usuarios"),
            (users.resetear_password_global, (11, users.ResetPasswordRequest(nueva_password="ficticia123"), user), "usuarios"),
            (users.cambiar_estado_global, (11, user), "usuarios"),
            (users.cambiar_estado, (11, user), "usuario_empresas"),
        ]:
            cursor = MagicMock()
            cursor.fetchone.return_value = {"total": 1, "estado": False}
            with patch.object(users, "DatabaseManager") as db, \
                 patch.object(users, "obtener_cuenta", return_value={"es_admin_global": False}), \
                 patch.object(users, "obtener_membresia", return_value={"rol": "Personal Técnico"}), \
                 patch.object(users, "generar_hash", return_value="hash-ficticio"):
                db.return_value.__enter__.return_value.get_cursor.return_value.__enter__.return_value = cursor
                fn(*args)
            updates = [c.args for c in cursor.execute.call_args_list if "UPDATE " in c.args[0]]
            self.assertEqual(len(updates), 1)
            self.assertIn(f"UPDATE {table}", updates[0][0])
            self.assertIn("session_version = session_version + 1", updates[0][0])
            self.assertEqual(updates[0][1][-1], 1 if table == "usuario_empresas" else 11)


if __name__ == "__main__":
    unittest.main()
