from typing import Any
import uuid

from fhir.resources.patient import Patient
from fhir.resources.observation import Observation
from fhir.resources.humanname import HumanName
from fhir.resources.identifier import Identifier
from fhir.resources.codeableconcept import CodeableConcept
from fhir.resources.coding import Coding
from fhir.resources.reference import Reference
from fhir.resources.quantity import Quantity
from fhir.resources.period import Period
from fhir.resources.annotation import Annotation


class FHIRResourceBuilder:
    @staticmethod
    def build_patient(
        id: str | None = None,
        identifier_value: str | None = None,
        family_name: str | None = None,
        given_name: str | None = None,
        birth_date: str | None = None,
        gender: str = "unknown",
        diabetes_type: str | None = None,
    ) -> dict[str, Any]:
        patient_id = id or str(uuid.uuid4())

        identifiers = [
            Identifier(
                system="urn:oid:2.16.840.1.113883.4.1.111",
                value=identifier_value or patient_id,
                use="official"
            )
        ]

        if diabetes_type:
            identifiers.append(
                Identifier(
                    system="urn:empoderamiento:diabetes-type",
                    value=diabetes_type,
                    use="secondary"
                )
            )

        name = HumanName(
            use="official",
            family=family_name or "Unknown",
            given=[given_name] if given_name else [],
        )

        telecom = []
        gender_map = {"type_1": "male", "type_2": "male", "prediabetes": "female"}

        patient_dict = {
            "resourceType": "Patient",
            "id": patient_id,
            "identifier": [i.model_dump(exclude_none=True) for i in identifiers],
            "name": [name.model_dump(exclude_none=True)],
            "gender": gender_map.get(diabetes_type, gender),
            "birthDate": birth_date,
        }

        return patient_dict

    @staticmethod
    def build_observation(
        patient_id: str,
        value: float,
        id: str | None = None,
        unit: str = "mg/dL",
        effective_datetime: str | None = None,
        loinc_code: str = "2339-0",
        status: str = "final",
        category: str = "laboratory",
        meal_context: str | None = None,
    ) -> dict[str, Any]:
        obs_id = id or str(uuid.uuid4())

        loinc_map = {
            "2339-0": ("Glucose", "Glucose [Mass/volume] in Capillary blood by Glucometer"),
            "1521-4": ("Glucose", "Glucose [Mass/volume] in Serum or Plasma --fasting"),
            "14743-9": ("Glucose", "Glucose CGM (Continuous Glucose Monitor)"),
            "4548-4": ("Hemoglobin A1c", "Hemoglobin A1c"),
        }

        code_info = loinc_map.get(loinc_code, loinc_map["2339-0"])

        interpretation = None
        if value < 54:
            interpretation = "LL"  # critical low
        elif value < 70:
            interpretation = "L"  # low
        elif value <= 180:
            interpretation = "N"  # normal
        elif value <= 250:
            interpretation = "H"  # high
        else:
            interpretation = "HH"  # critical high

        observation = {
            "resourceType": "Observation",
            "id": obs_id,
            "status": status,
            "category": [
                {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                            "code": category,
                            "display": category.capitalize(),
                        }
                    ]
                }
            ],
            "code": {
                "coding": [
                    {
                        "system": "http://loinc.org",
                        "code": loinc_code,
                        "display": code_info[1],
                    }
                ],
                "text": code_info[0],
            },
            "subject": {"reference": f"Patient/{patient_id}"},
            "effectiveDateTime": effective_datetime,
            "valueQuantity": {
                "value": value,
                "unit": unit,
                "system": "http://unitsofmeasure.org",
                "code": "mg/dL" if unit == "mg/dL" else unit,
            },
            "interpretation": [
                {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation",
                            "code": interpretation,
                        }
                    ]
                }
            ],
        }

        if meal_context:
            observation["bodySite"] = {
                "coding": [
                    {
                        "system": "urn:empoderamiento:meal-context",
                        "code": meal_context,
                        "display": meal_context.replace("_", " ").title(),
                    }
                ]
            }

        return observation

    @staticmethod
    def validate_fhir_resource(resource: dict) -> tuple[bool, list[str]]:
        errors = []
        resource_type = resource.get("resourceType")

        if not resource_type:
            errors.append("Missing 'resourceType'")
            return False, errors

        required_fields = {
            "Patient": ["name"],
            "Observation": ["status", "code", "subject"],
        }

        for field in required_fields.get(resource_type, []):
            if field not in resource or not resource[field]:
                errors.append(f"Missing required field '{field}'")

        return len(errors) == 0, errors