import json
from flask import Flask, request, jsonify, g, Response, render_template
from database import init_db, get_db
from adapters import detect_adapter, get_adapter, FormatError, CONTENT_TYPES
from services import audit, consent
from services.auth import create_facility, require_facility, require_admin


def create_app():
    app = Flask(__name__)
    init_db()

    @app.get("/")
    def home():
        return render_template("index.html")

    # ---- Facility management (admin only) ----
    @app.post("/api/facilities")
    @require_admin
    def register_facility():
        name = (request.get_json(silent=True) or {}).get("name", "").strip()
        if not name:
            return jsonify(error="name is required"), 400
        try:
            fid, key = create_facility(name)
        except Exception:
            return jsonify(error="Facility name already exists"), 409
        return jsonify(facility_id=fid, name=name, api_key=key), 201

    @app.get("/api/facilities")
    @require_admin
    def list_facilities():
        with get_db() as conn:
            rows = conn.execute("SELECT id, name, created_at FROM facilities").fetchall()
        return jsonify([dict(r) for r in rows])

    # ---- Ingest: format is auto-detected ----
    @app.post("/api/records")
    @require_facility
    def ingest():
        raw = request.get_data(as_text=True)
        fid = g.facility["id"]
        try:
            adapter = detect_adapter(raw)
            record = adapter.parse(raw)
        except FormatError as e:
            audit.log(fid, "INGEST", None, "FAILED", str(e))
            return jsonify(error=str(e)), 400

        pid = record["patient_id"]
        with get_db() as conn:
            existing = conn.execute("SELECT owner_facility FROM records WHERE patient_id=?", (pid,)).fetchone()
            if existing and existing["owner_facility"] != fid:
                audit.log(fid, "INGEST", pid, "DENIED", "record owned by another facility")
                return jsonify(error="Record owned by another facility"), 403
            conn.execute(
                """INSERT INTO records (patient_id, owner_facility, data, source_format) VALUES (?,?,?,?)
                   ON CONFLICT(patient_id) DO UPDATE SET data=excluded.data,
                   source_format=excluded.source_format, updated_at=CURRENT_TIMESTAMP""",
                (pid, fid, json.dumps(record), adapter.name),
            )
        audit.log(fid, "INGEST", pid, "OK", f"format={adapter.name}")
        return jsonify(patient_id=pid, detected_format=adapter.name,
                       observations=len(record["observations"])), 201

    # ---- Retrieve in any requested format (consent enforced) ----
    @app.get("/api/records/<patient_id>")
    @require_facility
    def fetch(patient_id):
        fid = g.facility["id"]
        fmt = request.args.get("format", "json").lower()
        try:
            adapter = get_adapter(fmt)
        except FormatError as e:
            return jsonify(error=str(e)), 400
        with get_db() as conn:
            row = conn.execute("SELECT * FROM records WHERE patient_id=?", (patient_id,)).fetchone()
        if not row:
            audit.log(fid, "FETCH", patient_id, "NOT_FOUND")
            return jsonify(error="Record not found"), 404
        if not consent.has_access(patient_id, fid, row["owner_facility"]):
            audit.log(fid, "FETCH", patient_id, "DENIED", "no patient consent")
            return jsonify(error="Access denied: patient consent not granted"), 403
        audit.log(fid, "FETCH", patient_id, "OK", f"format={fmt}")
        return Response(adapter.serialize(json.loads(row["data"])), mimetype=CONTENT_TYPES[fmt])

    # ---- Consent management (owner facility records patient's decision) ----
    @app.post("/api/consent")
    @require_facility
    def set_consent():
        d = request.get_json(silent=True) or {}
        pid, target, granted = d.get("patient_id"), d.get("facility_id"), d.get("granted")
        if not pid or target is None or granted is None:
            return jsonify(error="patient_id, facility_id and granted are required"), 400
        with get_db() as conn:
            row = conn.execute("SELECT owner_facility FROM records WHERE patient_id=?", (pid,)).fetchone()
        if not row:
            return jsonify(error="Record not found"), 404
        if row["owner_facility"] != g.facility["id"]:
            return jsonify(error="Only the owning facility can manage consent"), 403
        consent.set_consent(pid, int(target), bool(granted))
        audit.log(g.facility["id"], "CONSENT", pid, "OK", f"facility={target} granted={bool(granted)}")
        return jsonify(patient_id=pid, facility_id=target, granted=bool(granted))

    # ---- Audit trail ----
    @app.get("/api/audit")
    @require_admin
    def get_audit():
        with get_db() as conn:
            rows = conn.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT 200").fetchall()
        return jsonify([dict(r) for r in rows])

    return app


if __name__ == "__main__":
    create_app().run(debug=True, port=5000)
