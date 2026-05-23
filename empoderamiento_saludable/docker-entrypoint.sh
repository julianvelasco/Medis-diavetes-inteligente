#!/bin/bash
set -e

echo "Waiting for postgres at ${DATABASE_URL}..."
max_wait=60
counter=0
until python -c "import asyncio; from app.db.session import engine; 
async def check(): 
    async with engine.connect(): 
        pass
asyncio.run(check())" 2>/dev/null; do
  counter=$((counter+1))
  if [ $counter -ge $max_wait ]; then
    echo "ERROR: Database not available after ${max_wait}s"
    exit 1
  fi
  echo "  Waiting for database... ($counter/$max_wait)"
  sleep 2
done
echo "Database is ready!"

echo "Running migrations..."
PYTHONPATH=/app python -m alembic upgrade head

echo "Starting server..."
exec uvicorn main:app --host 0.0.0.0 --port 8000
