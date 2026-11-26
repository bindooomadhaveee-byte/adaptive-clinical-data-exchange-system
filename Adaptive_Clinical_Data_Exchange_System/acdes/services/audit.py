from database import get_db


def log(facility_id, action, patient_id, outcome, detail=""):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO audit_log (facility_id, action, patient_id, outcome, detail) VALUES (?,?,?,?,?)",
            (facility_id, action, patient_id, outcome, detail),
        )
