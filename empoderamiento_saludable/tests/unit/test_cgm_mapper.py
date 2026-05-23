import pytest
from app.services.fhir.cgm_device_mapper import CGMDeviceMapper, cgm_device_mapper


class TestCGMDeviceMapper:
    def test_build_device_dexcom_g7(self):
        device = cgm_device_mapper.build_device_resource("device-abc", "dexcom_g7")
        assert device["resourceType"] == "Device"
        assert device["manufacturer"] == "Dexcom"
        assert device["modelNumber"] == "G7"
        assert device["status"] == "active"
        assert "glucose-monitor" in str(device["specialization"])

    def test_build_device_freestyle_libre_3(self):
        device = cgm_device_mapper.build_device_resource("libre-123", "freestyle_libre_3")
        assert device["manufacturer"] == "Abbott"
        assert device["modelNumber"] == "FreeStyle Libre 3"

    def test_build_device_use_statement(self):
        from datetime import datetime, timezone
        usage = cgm_device_mapper.build_device_use_statement(
            device_id="device-xyz",
            device_uuid="fhir-device-uuid",
            patient_id="patient-123",
            start_date=datetime(2026, 1, 15, tzinfo=timezone.utc),
            source="dexcom_g6",
        )
        assert usage["resourceType"] == "DeviceUsage"
        assert usage["status"] == "active"
        assert usage["patient"]["reference"] == "Patient/patient-123"
        assert "timingPeriod" in usage
        assert usage["timingPeriod"]["start"].startswith("2026-01-15T00:00:00")

    def test_parse_dexcom_reading_valid(self):
        raw = {
            "glucoseValue": 120,
            "displayTime": "2026-01-15T10:30:00Z",
            "systemTime": "2026-01-15T10:30:00Z",
            "trend": {"direction": "flat"},
        }
        parsed = cgm_device_mapper.parse_dexcom_reading(raw)
        assert parsed is not None
        assert parsed["value"] == 120.0
        assert parsed["source"] == "dexcom"
        assert parsed["trend"] == "flat"

    def test_parse_dexcom_reading_egv_format(self):
        raw = {"egv": 95, "displayTime": "2026-01-15T10:30:00Z"}
        parsed = cgm_device_mapper.parse_dexcom_reading(raw)
        assert parsed is not None
        assert parsed["value"] == 95.0

    def test_parse_dexcom_reading_invalid(self):
        raw = {"invalid": "data"}
        parsed = cgm_device_mapper.parse_dexcom_reading(raw)
        assert parsed is None

    def test_parse_libre_reading_valid(self):
        raw = {
            "glucose": 135,
            "timestamp": "2026-01-15T10:30:00Z",
            "glucoseFlag": "M",
        }
        parsed = cgm_device_mapper.parse_libre_reading(raw)
        assert parsed is not None
        assert parsed["value"] == 135.0
        assert parsed["source"] == "libre"
        assert parsed["flag"] == "M"

    def test_parse_libre_reading_invalid(self):
        raw = {"not": "a glucose reading"}
        parsed = cgm_device_mapper.parse_libre_reading(raw)
        assert parsed is None

    def test_all_sources_have_snomed(self):
        for source in cgm_device_mapper.DEVICE_SNOMED_MAP:
            assert cgm_device_mapper.DEVICE_SNOMED_MAP[source] != ""
            assert len(cgm_device_mapper.DEVICE_SNOMED_MAP[source]) >= 5

    def test_all_sources_have_manufacturer(self):
        for source in cgm_device_mapper.MANUFACTURER_MAP:
            assert cgm_device_mapper.MANUFACTURER_MAP[source] != ""