import json
from .base import BaseAdapter, FormatError, validate_canonical


class JsonAdapter(BaseAdapter):
    """Native canonical JSON."""
    name = "json"

    def can_parse(self, raw):
        try:
            d = json.loads(raw)
            return isinstance(d, dict) and "patient_id" in d
        except ValueError:
            return False

    def parse(self, raw):
        try:
            return validate_canonical(json.loads(raw))
        except ValueError as e:
            raise FormatError(str(e))

    def serialize(self, record):
        return json.dumps(record, indent=2)
