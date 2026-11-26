"""Canonical record model used internally by every adapter.

{
  "patient_id": "P001",
  "name": "Jane Doe",
  "dob": "1990-05-20",
  "gender": "female",
  "observations": [
     {"code": "8867-4", "name": "Heart rate", "value": "72", "unit": "bpm", "date": "2026-01-01"}
  ]
}
"""


class FormatError(ValueError):
    pass


class BaseAdapter:
    name = "base"

    def can_parse(self, raw: str) -> bool:
        raise NotImplementedError

    def parse(self, raw: str) -> dict:
        raise NotImplementedError

    def serialize(self, record: dict) -> str:
        raise NotImplementedError


def validate_canonical(record: dict) -> dict:
    if not record.get("patient_id"):
        raise FormatError("patient_id is required")
    record.setdefault("name", "")
    record.setdefault("dob", "")
    record.setdefault("gender", "")
    record.setdefault("observations", [])
    for o in record["observations"]:
        for k in ("code", "name", "value", "unit", "date"):
            o.setdefault(k, "")
    return record
