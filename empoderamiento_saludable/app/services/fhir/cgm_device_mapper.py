from datetime import datetime, timezone
from typing import Any
import uuid

from fhir.resources.deviceusage import DeviceUsage
from fhir.resources.device import Device
from fhir.resources.identifier import Identifier
from fhir.resources.reference import Reference


class CGMDeviceMapper:
    DEVICE_LOINC = "14743-9"
    DEVICE_SNOMED_MAP = {
        "dexcom_g6": "112934000",
        "dexcom_g7": "112934001",
        "freestyle_libre_1": "721000119101",
        "freestyle_libre_2": "721000119102",
        "freestyle_libre_3": "721000119103",
        "medtronic_guardian": "105550000",
    }
    MANUFACTURER_MAP = {
        "dexcom_g6": "Dexcom",
        "dexcom_g7": "Dexcom",
        "freestyle_libre_1": "Abbott",
        "freestyle_libre_2": "Abbott",
        "freestyle_libre_3": "Abbott",
        "medtronic_guardian": "Medtronic",
    }
    MODEL_MAP = {
        "dexcom_g6": "G6",
        "dexcom_g7": "G7",
        "freestyle_libre_1": "FreeStyle Libre",
        "freestyle_libre_2": "FreeStyle Libre 2",
        "freestyle_libre_3": "FreeStyle Libre 3",
        "medtronic_guardian": "Guardian Connect",
    }

    def build_device_resource(self, device_id: str, source: str) -> dict[str, Any]:
        device_uuid = str(uuid.uuid4())
        manufacturer = self.MANUFACTURER_MAP.get(source, "Unknown")
        model = self.MODEL_MAP.get(source, "CGM Device")

        device = {
            "resourceType": "Device",
            "id": device_uuid,
            "deviceName": [
                {
                    "name": f"{model} ({source})",
                    "type": "user-friendly-name",
                }
            ],
            "type": {
                "coding": [
                    {
                        "system": "http://snomed.info/sct",
                        "code": self.DEVICE_SNOMED_MAP.get(source, "105550000"),
                        "display": "Continuous Glucose Monitor",
                    }
                ],
                "text": model,
            },
            "manufacturer": manufacturer,
            "modelNumber": model,
            "identifier": [
                {
                    "system": "urn:empoderamiento:cgm-device-id",
                    "value": device_id,
                }
            ],
            "status": "active",
            "specialization": [
                {
                    "systemType": {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/devicespecification-type",
                                "code": "glucose-monitor",
                            }
                        ]
                    }
                }
            ],
        }
        return device

    def build_device_use_statement(
        self,
        device_id: str,
        device_uuid: str,
        patient_id: str,
        start_date: datetime,
        source: str,
    ) -> dict[str, Any]:
        usage = {
            "resourceType": "DeviceUsage",
            "id": str(uuid.uuid4()),
            "status": "active",
            "patient": {"reference": f"Patient/{patient_id}"},
            "device": {
                "concept": {
                    "coding": [
                        {
                            "system": "http://snomed.info/sct",
                            "code": self.DEVICE_SNOMED_MAP.get(source, "105550000"),
                        }
                    ],
                    "text": self.MODEL_MAP.get(source, "CGM Device"),
                }
            },
            "timingPeriod": {
                "start": start_date.isoformat(),
            },
            "note": [
                {
                    "text": f"Active CGM monitoring via {self.MODEL_MAP.get(source, 'CGM')} ({source})",
                }
            ],
        }
        return usage

    def parse_dexcom_reading(self, raw: dict) -> dict[str, Any] | None:
        try:
            val = raw.get("glucoseValue") or raw.get("egv")
            dt = raw.get("displayTime") or raw.get("systemTime")
            if val is None or dt is None:
                return None
            return {
                "value": float(val),
                "datetime": dt,
                "trend": raw.get("trend", {}).get("direction") if isinstance(raw.get("trend"), dict) else raw.get("trend"),
                "source": "dexcom",
            }
        except (ValueError, TypeError):
            return None

    def parse_libre_reading(self, raw: dict) -> dict[str, Any] | None:
        try:
            val = raw.get("glucose") or raw.get("glucoseValue")
            dt = raw.get("timestamp") or raw.get("recordDate")
            if val is None or dt is None:
                return None
            return {
                "value": float(val),
                "datetime": dt,
                "flag": raw.get("glucoseFlag", raw.get("recordType")),
                "scan_timestamp": raw.get("scanTimestamp"),
                "source": "libre",
            }
        except (ValueError, TypeError):
            return None


cgm_device_mapper = CGMDeviceMapper()