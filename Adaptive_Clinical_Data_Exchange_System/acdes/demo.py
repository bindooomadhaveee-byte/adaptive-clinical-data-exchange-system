"""End-to-end demo using Flask's test client (no server needed).  Run: python demo.py"""
import os, tempfile
os.environ["ACDES_DB"] = os.path.join(tempfile.mkdtemp(), "demo.db")
from app import create_app

ADMIN = {"X-Admin-Key": "admin-secret-key"}
c = create_app().test_client()

a = c.post("/api/facilities", json={"name": "City Hospital"}, headers=ADMIN).get_json()
b = c.post("/api/facilities", json={"name": "Rural Clinic"}, headers=ADMIN).get_json()
ha, hb = {"X-API-Key": a["api_key"]}, {"X-API-Key": b["api_key"]}

print("1) City Hospital uploads an HL7 message")
print("  ", c.post("/api/records", data=open("sample_data/patient.hl7").read(), headers=ha).get_json())

print("2) Rural Clinic asks for it without consent")
r = c.get("/api/records/P002", headers=hb); print("  ", r.status_code, r.get_json())

print("3) Patient consents; Hospital grants access to Clinic")
c.post("/api/consent", json={"patient_id": "P002", "facility_id": b["facility_id"], "granted": True}, headers=ha)

print("4) Rural Clinic now fetches the record as FHIR")
print(c.get("/api/records/P002?format=fhir", headers=hb).data.decode())

print("5) Audit trail")
for e in c.get("/api/audit", headers=ADMIN).get_json():
    print("  ", e["timestamp"], e["action"], e["patient_id"], e["outcome"], e["detail"])
