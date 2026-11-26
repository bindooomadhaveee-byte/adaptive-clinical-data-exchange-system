import csv
import io
from .base import BaseAdapter, FormatError, validate_canonical

HEADER = ["patient_id", "name", "dob", "gender", "code", "obs_name", "value", "unit", "date"]


class CsvAdapter(BaseAdapter):
    """Flat CSV: one row per observation; patient columns repeated."""
    name = "csv"

    def can_parse(self, raw):
        first = raw.strip().split("\n")[0] if raw.strip() else ""
        return first.startswith("patient_id,")

    def parse(self, raw):
        rows = list(csv.DictReader(io.StringIO(raw)))
        if not rows:
            raise FormatError("CSV has no rows")
        first = rows[0]
        record = {
            "patient_id": first.get("patient_id", ""),
            "name": first.get("name", ""),
            "dob": first.get("dob", ""),
            "gender": first.get("gender", ""),
            "observations": [],
        }
        for r in rows:
            if r.get("code") or r.get("value"):
                record["observations"].append({
                    "code": r.get("code", ""), "name": r.get("obs_name", ""),
                    "value": r.get("value", ""), "unit": r.get("unit", ""),
                    "date": r.get("date", ""),
                })
        return validate_canonical(record)

    def serialize(self, record):
        out = io.StringIO()
        w = csv.writer(out, lineterminator="\n")
        w.writerow(HEADER)
        base = [record["patient_id"], record["name"], record["dob"], record["gender"]]
        for o in (record.get("observations") or [{}]):
            w.writerow(base + [o.get("code", ""), o.get("name", ""), o.get("value", ""),
                               o.get("unit", ""), o.get("date", "")])
        return out.getvalue()
