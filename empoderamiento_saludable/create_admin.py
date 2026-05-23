import asyncio
from app.db.session import AsyncSessionLocal
from app.repositories.user_repository import UserRepository
from app.core.security import hash_password

async def create_admin():
    async with AsyncSessionLocal() as db:
        repo = UserRepository(db)
        email = "admin@admin.com"
        
        # Check if exists
        existing = await repo.get_by_email(email)
        if existing:
            print("Admin already exists")
            return

        # Create admin
        hashed = hash_password("admin")
        user = await repo.create(
            email=email, 
            hashed_password=hashed, 
            full_name="Admin User"
        )
        
        # Set superuser status
        user.is_superuser = True
        user.is_active = True
        await db.commit()
        print("Admin user created successfully")

if __name__ == "__main__":
    asyncio.run(create_admin())
