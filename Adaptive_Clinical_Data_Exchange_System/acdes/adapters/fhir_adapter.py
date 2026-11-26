import json
from .base import BaseAdapter, FormatError, validate_canonical


class FhirAdapter(BaseAdapter):
    """Simplified FHIR R4 Bundle (Patient + Observation resources)."""
    name = "fhir"

    def can_parse(self, raw):
        try:
            d = json.loads(raw)
            return isinstance(d, dict) and d.get("resourceType") == "Bundle"
        except ValueError:
            return False

    def parse(self, raw):
        try:
            bundle = json.loads(raw)
        except ValueError as e:
            raise FormatError(str(e))
        record = {"observations": []}
        for entry in bundle.get("entry", []):
            res = entry.get("resource", {})
            rtype = res.get("resourceType")
            if rtype == "Patient":
                record["patient_id"] = res.get("id", "")
                n = (res.get("name") or [{}])[0]
                record["name"] = (" ".join(n.get("given", [])) + " " + n.get("family", "")).strip()
                record["dob"] = res.get("birthDate", "")
                record["gender"] = res.get("gender", "")
            elif rtype == "Observation":
                coding = (res.get("code", {}).get("coding") or [{}])[0]
                q = res.get("valueQuantity", {})
                record["observations"].append({
                    "code": coding.get("code", ""),
                    "name": coding.get("display", res.get("code", {}).get("text", "")),
                    "value": str(q.get("value", "")),
                    "unit": q.get("unit", ""),
                    "date": res.get("effectiveDateTime", ""),
                })
        return validate_canonical(record)

    def serialize(self, record):
        parts = record.get("name", "").split(" ")
        entries = [{"resource": {
            "resourceType": "Patient",
            "id": record["patient_id"],
            "name": [{"family": parts[-1] if parts else "", "given": parts[:-1]}],
            "birthDate": record.get("dob", ""),
            "gender": record.get("gender", ""),
        }}]
        for o in record.get("observations", []):
            try:
                val = float(o["value"])
            except (ValueError, TypeError):
                val = o["value"]
            entries.append({"resource": {
                "resourceType": "Observation",
                "status": "final",
                "code": {"coding": [{"code": o["code"], "display": o["name"]}]},
                "subject": {"reference": f"Patient/{record['patient_id']}"},
                "effectiveDateTime": o["date"],
                "valueQuantity": {"value": val, "unit": o["unit"]},
            }})
        return json.dumps({"resourceType": "Bundle", "type": "collection", "entry": entries}, indent=2)
