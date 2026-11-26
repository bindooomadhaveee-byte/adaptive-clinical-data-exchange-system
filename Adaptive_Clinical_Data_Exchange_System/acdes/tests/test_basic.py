import os, sys, tempfile, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["ACDES_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")

import pytest
from app import create_app

ADMIN = {"X-Admin-Key": "admin-secret-key"}
SAMPLES = os.path.join(ROOT, "sample_data")


def sample(name):
    with open(os.path.join(SAMPLES, name)) as f:
        return f.read()


@pytest.fixture(scope="module")
def setup():
    client = create_app().test_client()
    a = client.post("/api/facilities", json={"name": "Hospital A"}, headers=ADMIN).get_json()
    b = client.post("/api/facilities", json={"name": "Clinic B"}, headers=ADMIN).get_json()
    return client, a, b


@pytest.mark.parametrize("file,fmt,pid", [
    ("patient.json", "json", "P001"), ("patient.hl7", "hl7", "P002"),
    ("patient.csv", "csv", "P003"), ("patient_fhir.json", "fhir", "P004")])
def test_format_detection(setup, file, fmt, pid):
    client, a, _ = setup
    r = client.post("/api/records", data=sample(file), headers={"X-API-Key": a["api_key"]})
    assert r.status_code == 201
    assert r.get_json()["detected_format"] == fmt
    assert r.get_json()["patient_id"] == pid


def test_cross_format_conversion(setup):
    client, a, _ = setup
    r = client.get("/api/records/P002?format=fhir", headers={"X-API-Key": a["api_key"]})
    bundle = json.loads(r.data)
    assert bundle["resourceType"] == "Bundle"
    assert bundle["entry"][0]["resource"]["id"] == "P002"


def test_consent_flow(setup):
    client, a, b = setup
    hb = {"X-API-Key": b["api_key"]}
    assert client.get("/api/records/P001", headers=hb).status_code == 403
    client.post("/api/consent", json={"patient_id": "P001", "facility_id": b["facility_id"], "granted": True},
                headers={"X-API-Key": a["api_key"]})
    assert client.get("/api/records/P001?format=hl7", headers=hb).status_code == 200
    client.post("/api/consent", json={"patient_id": "P001", "facility_id": b["facility_id"], "granted": False},
                headers={"X-API-Key": a["api_key"]})
    assert client.get("/api/records/P001", headers=hb).status_code == 403


def test_auth_required(setup):
    client, _, _ = setup
    assert client.get("/api/records/P001").status_code == 401
    assert client.get("/api/audit").status_code == 403


def test_audit_has_entries(setup):
    client, _, _ = setup
    assert len(client.get("/api/audit", headers=ADMIN).get_json()) > 0
