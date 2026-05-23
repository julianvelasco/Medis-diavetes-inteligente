import pytest
from datetime import datetime, timezone
from app.services.fhir.hl7_adapter import HL7v2Message, HL7v2ToFHIRConverter, hl7_converter


SAMPLE_HL7_MESSAGE = """MSH|^~\\&|HIS|HOSPITAL|EMPOWER|APP|20260115120000||ORU^R01|MSG001|P|2.5
PID|||MRN12345^^^HOSPITAL||Garcia^Maria||19900515|F
OBX|1|NM|2339-0^Glucose^LN||127|mg/dL|70-100|H|||F|||20260115110000
OBX|2|NM|4548-4^Hemoglobin A1c^LN||7.2|%|4.0-5.6|H|||F|||20260110100000
OBX|3|NM|8480-6^Systolic BP^LN||130|mmHg|||F|||||20260115110000"""


class TestHL7v2Parsing:
    def test_parse_msh_segment(self):
        msg = HL7v2Message("MSH|^~\\&|HIS|HOSP|APP|DEST|20260115120000||ORU^R01|MSG001|P|2.5")
        msh = msg.get_segment("MSH")
        assert msh is not None
        assert msh.name == "MSH"
        assert msh.get(8) == "ORU^R01"

    def test_parse_pid_segment(self):
        msg = HL7v2Message("PID|||MRN001^^^HOSP||Doe^John||19850320|M")
        pid = msg.get_segment("PID")
        assert pid is not None
        assert pid.get(3, 0) == "MRN001"
        assert pid.get(5, 0) == "Doe"
        assert pid.get(5, 1) == "John"

    def test_parse_multiple_obx(self):
        msg = HL7v2Message("OBX|1|NM|2339-0^Glucose||100|mg/dL\r\nOBX|2|NM|1521-4^Fasting||95|mg/dL")
        obx_list = msg.get_all_segments("OBX")
        assert len(obx_list) == 2
        assert obx_list[0].get(3, 0) == "2339-0"
        assert obx_list[1].get(3, 0) == "1521-4"

    def test_parse_multiline_message(self):
        msg = HL7v2Message(SAMPLE_HL7_MESSAGE)
        pid = msg.get_segment("PID")
        assert pid is not None
        assert pid.get(5, 0) == "Garcia"
        obx_list = msg.get_all_segments("OBX")
        assert len(obx_list) == 3

    def test_get_missing_segment(self):
        msg = HL7v2Message("MSH|^~\\&|HIS")
        assert msg.get_segment("PID") is None


class TestHL7v2ToFHIR:
    def test_convert_patient(self):
        result = hl7_converter.convert_message(SAMPLE_HL7_MESSAGE, "patient-fhir-123")
        assert result["patient"]["resourceType"] == "Patient"
        assert result["patient"]["id"] == "patient-fhir-123"
        assert result["patient"]["name"][0]["family"] == "Garcia"
        assert result["patient"]["gender"] == "female"
        assert "1990-05-15" in result["patient"]["birthDate"]

    def test_convert_observations(self):
        result = hl7_converter.convert_message(SAMPLE_HL7_MESSAGE, "patient-fhir-123")
        obs = result["observations"]
        assert len(obs) == 3
        assert obs[0]["code"]["coding"][0]["code"] == "2339-0"
        assert obs[0]["valueQuantity"]["value"] == 127
        assert obs[0]["status"] == "final"

    def test_glucose_interpretation_normal(self):
        msg = HL7v2Message("OBX|1|NM|2339-0||100|mg/dL|||N|||20260115100000")
        result = hl7_converter.convert_message(msg.raw_text, "p1")
        assert result["observations"][0]["interpretation"][0]["coding"][0]["code"] == "N"

    def test_glucose_interpretation_low(self):
        msg = HL7v2Message("OBX|1|NM|2339-0||55|mg/dL|||L|||20260115100000")
        result = hl7_converter.convert_message(msg.raw_text, "p1")
        assert result["observations"][0]["interpretation"][0]["coding"][0]["code"] == "L"

    def test_glucose_interpretation_high(self):
        msg = HL7v2Message("OBX|1|NM|2339-0||220|mg/dL|||H|||20260115100000")
        result = hl7_converter.convert_message(msg.raw_text, "p1")
        assert result["observations"][0]["interpretation"][0]["coding"][0]["code"] == "H"

    def test_hba1c_value(self):
        result = hl7_converter.convert_message(SAMPLE_HL7_MESSAGE, "patient-fhir-123")
        hba1c_obs = next(
            (o for o in result["observations"] if o["code"]["coding"][0]["code"] == "4548-4"),
            None,
        )
        assert hba1c_obs is not None
        assert hba1c_obs["valueQuantity"]["value"] == 7.2

    def test_date_format_hl7(self):
        result = hl7_converter.convert_message(SAMPLE_HL7_MESSAGE, "p1")
        dates = [o["effectiveDateTime"] for o in result["observations"]]
        for d in dates:
            assert "T" in d
            assert "Z" in d or "+" in d or "-" in d[-6:]

    def test_unknown_loinc_keeps_code(self):
        msg = HL7v2Message("OBX|1|NM|99999-9^Unknown Test||50|units|||F|||20260115100000")
        result = hl7_converter.convert_message(msg.raw_text, "p1")
        assert result["observations"][0]["code"]["coding"][0]["code"] == "99999-9"