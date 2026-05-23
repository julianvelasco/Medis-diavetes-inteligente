import pytest
from datetime import date
from sqlalchemy import String, Date, select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from fhir.resources.patient import Patient

from app.services.fhir.converters import FHIRConverter

# 1. Definimos un modelo de prueba que coincida con la estructura de salida de FHIRConverter
class Base(DeclarativeBase):
    pass

class PatientModel(Base):
    __tablename__ = "test_patients"
    
    id: Mapped[str] = mapped_column(String, primary_key=True)
    family_name: Mapped[str | None] = mapped_column(String)
    given_name: Mapped[str | None] = mapped_column(String)
    gender: Mapped[str | None] = mapped_column(String)
    birth_date: Mapped[date | None] = mapped_column(Date)
    identifier_value: Mapped[str | None] = mapped_column(String)

# 2. Configuración de la base de datos asíncrona para pruebas (SQLite + aiosqlite en memoria)
TEST_DB_URL = "sqlite+aiosqlite:///:memory:"

@pytest.fixture
async def async_session():
    engine = create_async_engine(TEST_DB_URL)
    
    # Creamos las tablas en la base de datos en memoria para el test
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async_session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    
    async with async_session_factory() as session:
        yield session
    
    await engine.dispose()

@pytest.mark.asyncio
async def test_fhir_to_db_integration(async_session: AsyncSession):
    # A. Crear un recurso FHIR de ejemplo complejo
    patient_fhir = Patient(**{
        "resourceType": "Patient",
        "id": "fhir-integration-test-001",
        "identifier": [{"system": "urn:oid:2.16.840.1.113883.4.1.111", "value": "MRN-123-ABC"}],
        "name": [{"use": "official", "family": "Sánchez", "given": ["Elena"]}],
        "gender": "female",
        "birthDate": "1988-04-12"
    })

    # B. Mapear el recurso al formato de la base de datos usando el servicio
    db_data = FHIRConverter.from_fhir_patient(patient_fhir)

    # C. Persistir en SQLite asíncrono
    new_patient = PatientModel(**db_data)
    async_session.add(new_patient)
    await async_session.commit()

    # D. Recuperar y verificar que los datos persistidos sean correctos
    stmt = select(PatientModel).where(PatientModel.id == "fhir-integration-test-001")
    result = await async_session.execute(stmt)
    saved_patient = result.scalar_one()

    assert saved_patient.family_name == "Sánchez"
    assert saved_patient.given_name == "Elena"
    assert saved_patient.identifier_value == "MRN-123-ABC"
    assert saved_patient.gender == "female"