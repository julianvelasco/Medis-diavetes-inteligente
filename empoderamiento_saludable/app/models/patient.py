from datetime import date, datetime
from typing import Optional
from sqlalchemy import String, Date, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

# Se asume que Base se importa desde la configuración de la base de datos
from app.db.session import Base 

class Patient(Base):
    """
    Modelo de base de datos para Pacientes, diseñado para ser 
    100% compatible con los mapeos de FHIR R4.
    """
    __tablename__ = "patients"

    # El ID de FHIR suele ser un UUID o un string alfanumérico
    id: Mapped[str] = mapped_column(String(64), primary_key=True, index=True)
    
    # Identificador de negocio (ej. MRN, Cédula, NSS)
    identifier_value: Mapped[Optional[str]] = mapped_column(
        String(128), unique=True, index=True, comment="Identificador principal (MRN/OID)"
    )
    
    # Datos demográficos mapeados desde HumanName
    family_name: Mapped[Optional[str]] = mapped_column(String(128))
    given_name: Mapped[Optional[str]] = mapped_column(String(128))
    
    # FHIR gender: male | female | other | unknown
    gender: Mapped[Optional[str]] = mapped_column(String(20))
    
    # FHIR birthDate: YYYY-MM-DD
    birth_date: Mapped[Optional[date]] = mapped_column(Date)
    
    # Campo personalizado para la lógica de diabetes detectada en el ResourceBuilder
    diabetes_type: Mapped[Optional[str]] = mapped_column(
        String(50), comment="Tipo de diabetes: type_1, type_2, prediabetes"
    )

    # Campos de Auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:
        return f"<Patient(id={self.id}, name={self.given_name} {self.family_name})>"