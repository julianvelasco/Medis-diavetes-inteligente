import re
from datetime import datetime, timezone
from typing import Any
import uuid


class HL7v2Segment:
    def __init__(self, name: str, fields: list[str]):
        self.name = name
        self.fields = fields

    def get(self, index: int, component: int | None = None) -> str:
        if index >= len(self.fields):
            return ""
        field = self.fields[index]
        if component is None:
            return field.strip()
        components = field.split("^")
        if component < len(components):
            return components[component].strip()
        return ""

    def get_segment_string(self) -> str:
        return "|".join(self.fields)


class HL7v2Message:
    MSH = "MSH"
    PID = "PID"
    OBR = "OBR"
    OBX = "OBX"

    def __init__(self, raw_text: str):
        self.segments: dict[str, list[HL7v2Segment]] = {}
        self.raw_text = raw_text
        self._parse()

    def _parse(self):
        lines = self.raw_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        for line in lines:
            line = line.strip()
            if not line:
                continue
            if line.startswith("MSH"):
                first_pipe = line.index("|")
                seg_name = line[:first_pipe]
                rest = line[first_pipe + 1:]
                fields = [seg_name] + rest.split("|")
            else:
                fields = line.split("|")
            if fields:
                seg_name = fields[0]
                segment = HL7v2Segment(seg_name, fields)
                self.segments.setdefault(seg_name, []).append(segment)

    def get_segment(self, name: str, index: int = 0) -> HL7v2Segment | None:
        segs = self.segments.get(name, [])
        if index < len(segs):
            return segs[index]
        return None

    def get_all_segments(self, name: str) -> list[HL7v2Segment]:
        return self.segments.get(name, [])


class HL7v2ToFHIRConverter:
    LOINC_MAP = {
        "2339-0": "Glucose [Mass/volume] in Capillary blood",
        "1521-4": "Glucose [Mass/volume] in Serum or Plasma --fasting",
        "4548-4": "Hemoglobin A1c",
        "8867-4": "Heart rate",
        "8480-6": "Systolic blood pressure",
        "8462-4": "Diastolic blood pressure",
    }

    def convert_message(self, hl7_text: str, target_patient_id: str) -> dict[str, Any]:
        message = HL7v2Message(hl7_text)

        patient_dict = self._convert_patient(message, target_patient_id)
        observations = self._convert_observations(message, target_patient_id)

        return {
            "patient": patient_dict,
            "observations": observations,
        }

    def _convert_patient(self, message: HL7v2Message, target_patient_id: str) -> dict[str, Any]:
        pid = message.get_segment("PID")
        if not pid:
            return {"resourceType": "Patient", "id": target_patient_id}

        family = pid.get(5, 0)
        given = pid.get(5, 1)
        birth_date = pid.get(7)
        gender = pid.get(8, 0).lower()
        mrn = pid.get(3, 0)

        gender_map = {"m": "male", "f": "female", "u": "unknown"}
        mapped_gender = gender_map.get(gender, "unknown")

        return {
            "resourceType": "Patient",
            "id": target_patient_id,
            "identifier": (
                [{"system": "urn:oid:2.16.840.1.113883.4.1.111", "value": mrn}]
                if mrn else []
            ),
            "name": [
                {
                    "use": "official",
                    "family": family or "Unknown",
                    "given": [given] if given else [],
                }
            ],
            "gender": mapped_gender,
            "birthDate": self._format_hl7_date(birth_date),
        }

    def _convert_observations(self, message: HL7v2Message, patient_id: str) -> list[dict[str, Any]]:
        observations = []
        for obx in message.get_all_segments("OBX"):
            obs_id = str(uuid.uuid4())
            loinc_code = obx.get(3, 0)
            value_type = obx.get(2, 0)
            value = obx.get(5, 0)
            unit = obx.get(6, 0)
            obs_datetime = obx.get(14)
            status = "final"
            reference_range = obx.get(7)

            numeric_value = None
            if value_type in ("NM", "SN"):
                try:
                    numeric_value = float(value)
                except (ValueError, TypeError):
                    numeric_value = None

            fhir_obs = {
                "resourceType": "Observation",
                "id": obs_id,
                "status": status,
                "category": [
                    {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                "code": "laboratory",
                                "display": "Laboratory",
                            }
                        ]
                    }
                ],
                "code": {
                    "coding": [
                        {
                            "system": "http://loinc.org",
                            "code": loinc_code,
                            "display": self.LOINC_MAP.get(loinc_code, "Unknown"),
                        }
                    ]
                },
                "subject": {"reference": f"Patient/{patient_id}"},
                "effectiveDateTime": self._format_hl7_date(obs_datetime),
                "interpretation": [],
            }

            if numeric_value is not None:
                fhir_obs["valueQuantity"] = {
                    "value": numeric_value,
                    "unit": unit or "mg/dL",
                }

                if loinc_code == "2339-0" or loinc_code == "1521-4":
                    if numeric_value < 54 or numeric_value > 400:
                        interp = "LL" if numeric_value < 54 else "HH"
                    elif numeric_value < 70 or numeric_value > 180:
                        interp = "L" if numeric_value < 70 else "H"
                    else:
                        interp = "N"
                    fhir_obs["interpretation"] = [
                        {
                            "coding": [
                                {
                                    "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation",
                                    "code": interp,
                                }
                            ]
                        }
                    ]
            else:
                fhir_obs["valueString"] = value

            if reference_range:
                parts = reference_range.split("-")
                if len(parts) == 2:
                    try:
                        fhir_obs["referenceRange"] = [
                            {"low": {"value": float(parts[0])}, "high": {"value": float(parts[1])}}
                        ]
                    except ValueError:
                        pass

            observations.append(fhir_obs)

        return observations

    def _format_hl7_date(self, hl7_date: str | None) -> str | None:
        if not hl7_date:
            return None
        hl7_date = hl7_date.strip()
        formats = [
            "%Y%m%d%H%M%S",
            "%Y%m%d%H%M",
            "%Y%m%d",
            "%Y%m%d%H%M%S.%f",
        ]
        for fmt in formats:
            try:
                dt = datetime.strptime(hl7_date, fmt)
                return dt.replace(tzinfo=timezone.utc).isoformat()
            except ValueError:
                continue
        return hl7_date


hl7_converter = HL7v2ToFHIRConverter()