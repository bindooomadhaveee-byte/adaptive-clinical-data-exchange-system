# Adaptive Clinical Data Exchange System (ACDES)

A simple base project (Python / Flask / SQLite) that lets healthcare facilities exchange patient data
even when they use different formats.

## Key ideas
| Feature | How it works |
|---|---|
| **Adaptive format detection** | Upload JSON, FHIR Bundle, HL7 v2 or CSV; `adapters/` auto-detects and parses it |
| **Canonical record** | Every format is converted to one internal model (`adapters/base.py`) |
| **Output in any format** | `GET /api/records/<id>?format=json|fhir|hl7|csv` |
| **Patient consent** | Other facilities can read a record only if consent is granted |
| **Authentication** | Per-facility API keys; admin key for registration and audit |
| **Audit trail** | Every ingest / fetch / consent action is logged |

## Project structure
```
acdes/
├── app.py              # Flask API
├── config.py           # DB path, admin key
├── database.py         # SQLite schema
├── adapters/           # json, fhir, hl7, csv adapters + auto-detection
├── services/           # auth, consent, audit
├── templates/index.html
├── sample_data/        # example files in each format
├── tests/test_basic.py
└── demo.py             # runnable walkthrough
```

## Run
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

python demo.py                  # quick walkthrough, no server needed
python app.py                   # start server at http://localhost:5000
pytest                          # run tests
```

## Example (server running)
```bash
# 1. register a facility (admin)
curl -X POST localhost:5000/api/facilities -H "X-Admin-Key: admin-secret-key" \
     -H "Content-Type: application/json" -d '{"name":"City Hospital"}'

# 2. upload any format (auto-detected)
curl -X POST localhost:5000/api/records -H "X-API-Key: <KEY>" --data-binary @sample_data/patient.hl7

# 3. fetch as FHIR
curl localhost:5000/api/records/P002?format=fhir -H "X-API-Key: <KEY>"

# 4. grant another facility access
curl -X POST localhost:5000/api/consent -H "X-API-Key: <KEY>" -H "Content-Type: application/json" \
     -d '{"patient_id":"P002","facility_id":2,"granted":true}'
```

## Extending
- Add a new format: create a class in `adapters/` with `can_parse / parse / serialize` and register it in `adapters/__init__.py`.
- For production: use HTTPS, hashed API keys, a real DB (PostgreSQL), encryption at rest, and OAuth2/SMART on FHIR.

> Educational base project. Not certified for real patient data (HIPAA/GDPR compliance requires further work).
