from __future__ import annotations
from typing import TYPE_CHECKING
from sqlalchemy.ext.asyncio import AsyncSession

if TYPE_CHECKING:
    from app.models.user import User


class UserRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, user_id: str) -> "User | None":
        from app.models.user import User
        result = await self.db.get(User, user_id)
        return result

    async def get_by_email(self, email: str) -> "User | None":
        from app.models.user import User
        from sqlalchemy import select
        result = await self.db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def create(self, email: str, hashed_password: str, full_name: str | None = None) -> "User":
        from app.models.user import User
        user = User(email=email, hashed_password=hashed_password, full_name=full_name)
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)
        return user

    async def update_fhir_patient_id(self, user_id: str, fhir_patient_id: str) -> "User | None":
        user = await self.get_by_id(user_id)
        if user:
            user.fhir_patient_id = fhir_patient_id
            await self.db.flush()
        return user
