import pytest
from fhir.resources.patient import Patient
from app.services.fhir.converters import FHIRConverter

def test_from_fhir_patient_mapping_complex_json():
    """
    Prueba unitaria para verificar que un recurso FHIR Patient complejo se mapee 
    correctamente a un diccionario compatible con modelos SQLAlchemy.
    """
    # 1. Definir un JSON de FHIR Patient con múltiples nombres e identificadores
    # Esto simula un recurso real que podría venir de un servidor externo (EHR).
    complex_json = {
        "resourceType": "Patient",
        "id": "fhir-id-123",
        "identifier": [
            {
                "system": "http://example.org/other-system",
                "value": "IGNORE-ME"
            },
            {
                "system": "urn:oid:2.16.840.1.113883.4.1.111",
                "value": "TARGET-MRN-456"
            }
        ],
        "name": [
            {
                "use": "usual",
                "given": ["Tito"]
            },
            {
                "use": "official",
                "family": "Ramírez",
                "given": ["Juan", "Carlos"]
            }
        ],
        "gender": "male",
        "birthDate": "1975-10-20",
        "active": True
    }

    # 2. Inicializar el objeto Patient de fhir.resources (realiza validación interna de tipos)
    patient_resource = Patient(**complex_json)

    # 3. Ejecutar la conversión a diccionario plano para SQLAlchemy
    result = FHIRConverter.from_fhir_patient(patient_resource)

    # 4. Verificaciones
    # Atributos básicos y fechas
    assert result["id"] == "fhir-id-123"
    assert result["gender"] == "male"
    assert str(result["birth_date"]) == "1975-10-20"

    # Lógica de nombre: debe elegir el 'official' y concatenar nombres de pila (given)
    assert result["family_name"] == "Ramírez"
    assert result["given_name"] == "Juan Carlos"

    # Lógica de identificador: debe filtrar por el system_oid específico definido en el servicio
    assert result["identifier_value"] == "TARGET-MRN-456"

    # Asegurar que campos del recurso FHIR que no mapeamos a BD no se filtren en el dict
    assert "active" not in result