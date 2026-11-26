from database import get_db


def set_consent(patient_id, facility_id, granted: bool):
    with get_db() as conn:
        conn.execute(
            """INSERT INTO consents (patient_id, facility_id, granted) VALUES (?,?,?)
               ON CONFLICT(patient_id, facility_id)
               DO UPDATE SET granted=excluded.granted, updated_at=CURRENT_TIMESTAMP""",
            (patient_id, facility_id, int(granted)),
        )


def has_access(patient_id, facility_id, owner_facility) -> bool:
    if facility_id == owner_facility:
        return True
    with get_db() as conn:
        row = conn.execute(
            "SELECT granted FROM consents WHERE patient_id=? AND facility_id=?",
            (patient_id, facility_id),
        ).fetchone()
    return bool(row and row["granted"])
