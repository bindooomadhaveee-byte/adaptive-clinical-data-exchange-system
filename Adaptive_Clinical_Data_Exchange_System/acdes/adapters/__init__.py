from .base import FormatError
from .json_adapter import JsonAdapter
from .fhir_adapter import FhirAdapter
from .hl7_adapter import Hl7Adapter
from .csv_adapter import CsvAdapter

# Order matters: FHIR is checked before generic JSON.
ADAPTERS = [FhirAdapter(), Hl7Adapter(), CsvAdapter(), JsonAdapter()]
BY_NAME = {a.name: a for a in ADAPTERS}
CONTENT_TYPES = {"json": "application/json", "fhir": "application/fhir+json",
                 "hl7": "text/plain", "csv": "text/csv"}


def detect_adapter(raw: str):
    """The 'adaptive' part: pick the right parser from the payload itself."""
    for a in ADAPTERS:
        if a.can_parse(raw):
            return a
    raise FormatError("Unrecognised data format. Supported: json, fhir, hl7, csv")


def get_adapter(name: str):
    if name not in BY_NAME:
        raise FormatError(f"Unsupported format '{name}'. Supported: {', '.join(BY_NAME)}")
    return BY_NAME[name]
