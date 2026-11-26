from .base import BaseAdapter, FormatError, validate_canonical

GENDER_IN = {"M": "male", "F": "female", "O": "other", "U": "unknown"}
GENDER_OUT = {v: k for k, v in GENDER_IN.items()}


def _date(d):
    return f"{d[:4]}-{d[4:6]}-{d[6:8]}" if len(d) >= 8 else d


class Hl7Adapter(BaseAdapter):
    """Simplified HL7 v2 (ORU^R01): MSH, PID, OBX segments."""
    name = "hl7"

    def can_parse(self, raw):
        return raw.lstrip().startswith("MSH|")

    def parse(self, raw):
        record = {"observations": []}
        for line in raw.replace("\r", "\n").split("\n"):
            line = line.strip()
            if not line:
                continue
            f = line.split("|")
            if f[0] == "PID":
                record["patient_id"] = f[3].split("^")[0] if len(f) > 3 else ""
                name = f[5].split("^") if len(f) > 5 else []
                record["name"] = " ".join(reversed(name[:2])).strip() if name else ""
                record["dob"] = _date(f[7]) if len(f) > 7 else ""
                record["gender"] = GENDER_IN.get(f[8] if len(f) > 8 else "", "unknown")
            elif f[0] == "OBX":
                ident = f[3].split("^") if len(f) > 3 else ["", ""]
                record["observations"].append({
                    "code": ident[0],
                    "name": ident[1] if len(ident) > 1 else "",
                    "value": f[5] if len(f) > 5 else "",
                    "unit": f[6] if len(f) > 6 else "",
                    "date": _date(f[14]) if len(f) > 14 else "",
                })
        if "patient_id" not in record:
            raise FormatError("HL7 message has no PID segment")
        return validate_canonical(record)

    def serialize(self, record):
        parts = record.get("name", "").split(" ")
        family, given = (parts[-1], " ".join(parts[:-1])) if parts else ("", "")
        dob = record.get("dob", "").replace("-", "")
        lines = [
            "MSH|^~\\&|ACDES|HUB|||||ORU^R01|1|P|2.5",
            f"PID|1||{record['patient_id']}||{family}^{given}||{dob}|{GENDER_OUT.get(record.get('gender'), 'U')}",
        ]
        for i, o in enumerate(record.get("observations", []), 1):
            lines.append(f"OBX|{i}|NM|{o['code']}^{o['name']}||{o['value']}|{o['unit']}||||||||{o['date'].replace('-', '')}")
        return "\r".join(lines)
