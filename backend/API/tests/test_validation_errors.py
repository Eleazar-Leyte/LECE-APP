"""Pruebas de regresión del manejador 422, sin operaciones de base de datos."""
import unittest

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, field_validator

from main import app as real_app, validation_exception_handler


class Probe(BaseModel):
    nss: str = Field(max_length=20)
    rfc: str
    nueva_password: str

    @field_validator("nueva_password")
    @classmethod
    def reject(cls, value):
        # Validador intencionalmente inseguro: simula un mensaje con el secreto.
        raise ValueError(f"Valor rechazado: {value}")


class MapProbe(BaseModel):
    consumo: dict[str, int]


probe = FastAPI()
probe.add_exception_handler(RequestValidationError, validation_exception_handler)


@probe.post("/probe")
def validate(data: Probe):
    return {"ok": True}


@probe.post("/batch")
def validate_batch(data: list[Probe]):
    return {"ok": True}


@probe.post("/map")
def validate_map(data: MapProbe):
    return {"ok": True}


@probe.get("/forbidden")
def forbidden():
    raise HTTPException(403, "Acceso denegado")


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(probe)

    def assert_safe(self, response, *secrets):
        self.assertEqual(response.status_code, 422)
        for secret in secrets:
            self.assertNotIn(secret, response.text)
        details = response.json()["detail"]
        self.assertTrue(details)
        for error in details:
            self.assertEqual(set(error), {"loc", "msg", "type"})
        return details

    def test_sensitive_input_and_custom_message(self):
        nss = "FICTICIO-NSS-VALOR-EXCESIVO-123"
        password = "CLAVE-FICTICIA-NO-REAL-987"
        response = self.client.post("/probe", json={
            "nss": nss, "rfc": 123456789, "nueva_password": password
        })
        details = self.assert_safe(response, nss, password, "123456789")
        self.assertIn(["body", "nss"], [item["loc"] for item in details])
        self.assertIn(["body", "nueva_password"], [item["loc"] for item in details])

    def test_missing_fields_and_batch_index(self):
        response = self.client.post("/batch", json=[{}])
        details = self.assert_safe(response)
        self.assertIn(["body", 0, "rfc"], [item["loc"] for item in details])

    def test_arbitrary_mapping_key(self):
        secret = "CLAVE-PRIVADA-FICTICIA-123"
        response = self.client.post("/map", json={"consumo": {secret: "no-numero"}})
        details = self.assert_safe(response, secret, "no-numero")
        self.assertEqual(details[0]["loc"], ["body", "consumo", "<campo>"])

    def test_malformed_json(self):
        secret = "SECRETO-FICTICIO-JSON"
        response = self.client.post("/probe",
            content='{"nss": "' + secret + '"',
            headers={"Content-Type": "application/json"})
        self.assert_safe(response, secret)

    def test_handler_registered_health_and_other_http_errors(self):
        self.assertIs(real_app.exception_handlers[RequestValidationError],
                      validation_exception_handler)
        response = TestClient(real_app).get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        response = self.client.get("/forbidden")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json(), {"detail": "Acceso denegado"})


if __name__ == "__main__":
    unittest.main()
