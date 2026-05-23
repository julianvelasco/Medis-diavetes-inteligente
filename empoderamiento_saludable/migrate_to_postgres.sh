#!/bin/bash
# Migration script to switch from SQLite to PostgreSQL
# Usage: ./migrate_to_postgres.sh

set -e

echo "=== PostgreSQL Migration Script ==="
echo ""

# Check if DATABASE_URL is set
if [ -z "$DATABASE_URL" ]; then
    echo "Error: DATABASE_URL not set"
    echo "Please set it or use: export DATABASE_URL='postgresql+asyncpg://user:pass@host:5432/dbname'"
    exit 1
fi

echo "Current DATABASE_URL: $DATABASE_URL"
echo ""

# Confirm before proceeding
read -p "This will create/upgrade the database. Continue? (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Aborted."
    exit 1
fi

echo ""
echo "Running Alembic migrations..."
cd "$(dirname "$0")/.."

# Run migrations
python -m alembic upgrade head

echo ""
echo "=== Migration Complete ==="
echo ""

# Verify connection
python -c "
import asyncio
from sqlalchemy import text
from app.db.session import AsyncSessionLocal

async def verify():
    async with AsyncSessionLocal() as session:
        result = await session.execute(text('SELECT version()'))
        print('PostgreSQL version:', result.scalar())
        result = await session.execute(text('SELECT current_database()'))
        print('Database:', result.scalar())
        result = await session.execute(text('SELECT count(*) FROM information_schema.tables WHERE table_schema = \\'public\\''))
        print('Tables:', result.scalar())

asyncio.run(verify())
"

echo ""
echo "Success! Your database is now using PostgreSQL."