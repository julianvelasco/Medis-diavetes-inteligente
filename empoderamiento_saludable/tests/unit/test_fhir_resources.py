import pytest
from datetime import datetime, timezone
from app.services.fhir.resource_builder import FHIRResourceBuilder


class TestFHIRResourceBuilder:
    def test_build_patient_minimal(self):
        patient = FHIRResourceBuilder.build_patient()
        assert patient["resourceType"] == "Patient"
        assert "id" in patient
        assert "identifier" in patient
        assert "name" in patient

    def test_build_patient_full(self):
        patient = FHIRResourceBuilder.build_patient(
            id="patient-123",
            identifier_value="NSS-456",
            family_name="Garcia",
            given_name="Maria",
            birth_date="1990-05-15",
            gender="female",
            diabetes_type="type_2",
        )
        assert patient["id"] == "patient-123"
        assert patient["birthDate"] == "1990-05-15"

    def test_build_observation_glucose(self):
        obs = FHIRResourceBuilder.build_observation(
            patient_id="patient-123",
            value=120.5,
            unit="mg/dL",
            effective_datetime="2026-01-15T08:30:00Z",
            loinc_code="2339-0",
        )
        assert obs["resourceType"] == "Observation"
        assert obs["status"] == "final"
        assert obs["valueQuantity"]["value"] == 120.5
        assert obs["subject"]["reference"] == "Patient/patient-123"
        assert "2339-0" in obs["code"]["coding"][0]["code"]

    def test_build_observation_critical_low(self):
        obs = FHIRResourceBuilder.build_observation(
            patient_id="patient-123", value=45
        )
        interpretation = obs["interpretation"][0]["coding"][0]["code"]
        assert interpretation == "LL"

    def test_build_observation_normal(self):
        obs = FHIRResourceBuilder.build_observation(
            patient_id="patient-123", value=110
        )
        interpretation = obs["interpretation"][0]["coding"][0]["code"]
        assert interpretation == "N"

    def test_build_observation_critical_high(self):
        obs = FHIRResourceBuilder.build_observation(
            patient_id="patient-123", value=350
        )
        interpretation = obs["interpretation"][0]["coding"][0]["code"]
        assert interpretation == "HH"

    def test_build_observation_with_meal_context(self):
        obs = FHIRResourceBuilder.build_observation(
            patient_id="patient-123", value=150, meal_context="postprandial"
        )
        assert "bodySite" in obs

    def test_validate_fhir_resource_valid(self):
        patient = FHIRResourceBuilder.build_patient(
            family_name="Test", given_name="User"
        )
        valid, errors = FHIRResourceBuilder.validate_fhir_resource(patient)
        assert valid is True
        assert len(errors) == 0

    def test_validate_fhir_resource_missing_type(self):
        valid, errors = FHIRResourceBuilder.validate_fhir_resource({})
        assert valid is False
        assert "Missing 'resourceType'" in errors

    def test_validate_fhir_resource_missing_fields(self):
        obs = {"resourceType": "Observation", "status": "final"}
        valid, errors = FHIRResourceBuilder.validate_fhir_resource(obs)
        assert valid is False
        assert "Missing required field 'code'" in errors
        assert "Missing required field 'subject'" in errors

    def test_loinc_codes(self):
        codes = ["2339-0", "1521-4", "14743-9", "4548-4"]
        for code in codes:
            obs = FHIRResourceBuilder.build_observation(
                patient_id="patient-123", value=100, loinc_code=code
            )
            assert obs["code"]["coding"][0]["code"] == code