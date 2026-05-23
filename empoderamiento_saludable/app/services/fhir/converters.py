from datetime import datetime, date
from typing import Any, Dict
from dateutil import parser
from fhir.resources.patient import Patient
from fhir.resources.observation import Observation
from fhir.resources.codeableconcept import CodeableConcept
from fhir.resources.coding import Coding
from fhir.resources.quantity import Quantity
from fhir.resources.reference import Reference

class FHIRConverter:
    """
    Servicio encargado de transformar modelos de SQLAlchemy a recursos FHIR R4.
    """

    @staticmethod
    def to_fhir_observation(db_model: Any) -> Observation:
        """
        Convierte un registro de base de datos (ej. GlucoseReading) 
        en un recurso FHIR Observation de tipo Glucosa en Sangre.
        """
        
        # 1. Definir el código LOINC para Glucosa en Sangre (2339-0)
        glucose_code = CodeableConcept(
            coding=[
                Coding(
                    system="http://loinc.org",
                    code="2339-0",
                    display="Glucose [Mass/volume] in Blood"
                )
            ],
            text="Glucosa en sangre"
        )

        # 2. Configurar la categoría (vital-signs)
        category = CodeableConcept(
            coding=[
                Coding(
                    system="http://terminology.hl7.org/CodeSystem/observation-category",
                    code="vital-signs",
                    display="Vital Signs"
                )
            ]
        )

        # 3. Mapear el valor y la unidad (usando UCUM para interoperabilidad)
        value_quantity = Quantity(
            value=float(db_model.value),
            unit="mg/dL",
            system="http://unitsofmeasure.org",
            code="mg/dL"
        )

        # 4. Construir el recurso Observation
        observation_data = {
            "status": "final",
            "category": [category],
            "code": glucose_code,
            "subject": Reference(reference=f"Patient/{getattr(db_model, 'fhir_patient_id', 'unknown')}"),
            "effectiveDateTime": db_model.effective_datetime.isoformat(),
            "valueQuantity": value_quantity,
            "meta": {
                "lastUpdated": datetime.now().isoformat(),
                "profile": ["http://hl7.org/fhir/StructureDefinition/vitalsigns"]
            }
        }

        # Si el modelo tiene un ID de base de datos, lo asignamos como ID lógico de FHIR
        if hasattr(db_model, 'id'):
            observation_data["id"] = str(db_model.id)

        return Observation(**observation_data)

    @staticmethod
    def observation_to_dict(observation: Observation) -> Dict[str, Any]:
        """
        Serializa el objeto FHIR a un diccionario compatible con JSON.
        """
        return observation.model_dump(exclude_none=True) if hasattr(observation, "model_dump") else observation.dict()

    @staticmethod
    def to_fhir_patient(db_patient: Any) -> Patient:
        """
        Transforma un modelo Patient de SQLAlchemy en un recurso FHIR Patient.
        """
        # Evitamos importación circular importando dentro del método
        from app.services.fhir.resource_builder import FHIRResourceBuilder
        
        patient_data = FHIRResourceBuilder.build_patient(
            id=db_patient.id,
            identifier_value=db_patient.identifier_value,
            family_name=db_patient.family_name,
            given_name=db_patient.given_name,
            birth_date=db_patient.birth_date.isoformat() if db_patient.birth_date else None,
            gender=db_patient.gender or "unknown",
            diabetes_type=db_patient.diabetes_type
        )
        return Patient(**patient_data)

    @staticmethod
    def from_fhir_patient(patient: Patient) -> Dict[str, Any]:
        """
        Transforma un recurso FHIR Patient en un diccionario de atributos
        listo para ser usado en un modelo de SQLAlchemy.
        """
        data = {
            "id": patient.id,
            "gender": patient.gender,
        }

        # Normalización de la fecha de nacimiento para SQLAlchemy (string -> date)
        if patient.birthDate:
            if isinstance(patient.birthDate, (date, datetime)):
                data["birth_date"] = patient.birthDate
            else:
                # fhir.resources suele manejar esto, pero aseguramos compatibilidad
                data["birth_date"] = parser.parse(str(patient.birthDate)).date()
        else:
            data["birth_date"] = None

        # Extracción lógica del nombre
        if patient.name and len(patient.name) > 0:
            # Intentamos obtener el nombre marcado como 'official', o el primero de la lista
            name_obj = next((n for n in patient.name if n.use == "official"), patient.name[0])
            data["family_name"] = name_obj.family
            # Unimos los nombres de pila en un solo string
            data["given_name"] = " ".join(name_obj.given) if name_obj.given else None

        # Extracción del identificador principal
        if patient.identifier and len(patient.identifier) > 0:
            # Buscamos el identificador que coincida con el sistema OID estándar de tu app
            system_oid = "urn:oid:2.16.840.1.113883.4.1.111"
            main_identifier = next(
                (i.value for i in patient.identifier if i.system == system_oid),
                patient.identifier[0].value
            )
            data["identifier_value"] = main_identifier

            # Extracción del tipo de diabetes (campo personalizado definido en el ResourceBuilder)
            diabetes_id = next(
                (i.value for i in patient.identifier if i.system == "urn:empoderamiento:diabetes-type"),
                None
            )
            if diabetes_id:
                data["diabetes_type"] = diabetes_id

        return data