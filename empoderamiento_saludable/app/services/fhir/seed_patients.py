import asyncio
import os
import sys
from datetime import datetime

# Añadimos el directorio raíz al path para poder importar los módulos de la app
# Para que 'from app.models...' funcione, necesitamos el directorio que CONTIENE la carpeta 'app'
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "../../../"))
sys.path.append(project_root)

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from fhir.resources.patient import Patient as FHIRPatient
from app.models.patient import Patient as DBPatient
from app.services.fhir.resource_builder import FHIRResourceBuilder
from app.services.fhir.converters import FHIRConverter

async def seed_patients():
    # Obtener URL de base de datos desde el entorno (Docker usa el nombre del servicio 'db')
    database_url = os.getenv(
        "DATABASE_URL", 
        "postgresql+asyncpg://postgres:secure_password_here@localhost:5432/empoderamiento_db"
    )
    
    print(f"--- Iniciando Carga de Datos de Prueba en: {database_url.split('@')[-1]} ---")
    
    engine = create_async_engine(database_url)

    # Asegurar que las tablas existan antes de sembrar datos
    # Importamos los modelos aquí para que SQLAlchemy los registre en la MetaData
    from app.models.patient import Patient as DBPatient
    # Asumimos que Base es la base declarativa utilizada en tus modelos
    from app.models.patient import Base 

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print(f"[+] Conectado a {database_url.split('@')[-1]}. Estructura verificada/creada.")

    async_session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

    test_patients_data = [
        {"family_name": "García", "given_name": "Juan", "birth_date": "1980-05-15", "gender": "male", "diabetes_type": "type_2"},
        {"family_name": "Rodríguez", "given_name": "María", "birth_date": "1992-08-22", "gender": "female", "diabetes_type": "type_1"},
        {"family_name": "López", "given_name": "Carlos", "birth_date": "1975-11-30", "gender": "male", "diabetes_type": "prediabetes"},
        {"family_name": "Martínez", "given_name": "Ana", "birth_date": "1985-03-10", "gender": "female", "diabetes_type": "type_2"},
        {"family_name": "Sánchez", "given_name": "Pedro", "birth_date": "2000-01-01", "gender": "male", "diabetes_type": "type_1"},
    ]

    async with async_session() as session:
        for p_data in test_patients_data:
            # 1. Crear el diccionario compatible con FHIR R4 usando el Builder
            fhir_dict = FHIRResourceBuilder.build_patient(**p_data)
            
            # 2. Instanciar el recurso FHIR para validación interna
            patient_resource = FHIRPatient(**fhir_dict)
            
            # 3. Convertir el recurso FHIR al formato plano de la Base de Datos
            db_data = FHIRConverter.from_fhir_patient(patient_resource)
            
            # 4. Crear instancia del modelo SQLAlchemy y persistir
            db_patient = DBPatient(**db_data)
            session.add(db_patient)
            print(f"[+] Preparado: {p_data['given_name']} {p_data['family_name']} ({p_data['diabetes_type']})")

        try:
            await session.commit()
            print(f"\n[ÉXITO] Se han cargado 5 pacientes en la base de datos.")
        except Exception as e:
            await session.rollback()
            print(f"\n[ERROR] Falló la persistencia de datos: {e}")
        finally:
            await session.close()

    await engine.dispose()

if __name__ == "__main__":
    # Ejecutar la corrutina asíncrona
    asyncio.run(seed_patients())