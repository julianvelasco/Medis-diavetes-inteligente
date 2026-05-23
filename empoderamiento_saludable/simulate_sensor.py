import asyncio
import json
import random
import time
from datetime import datetime, timezone
import websockets
from app.core.security import create_access_token
from app.db.session import AsyncSessionLocal
from app.models.user import User
from sqlalchemy.future import select

# Configuración
WS_URL = "ws://localhost:8000/api/v1/ws/ws/glucose/"
USER_EMAIL = "demo@medi.com"

async def get_token():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.email == USER_EMAIL))
        user = result.scalars().first()
        if not user:
            print(f"Error: Usuario {USER_EMAIL} no encontrado")
            return None
        # Generar token de 1 hora (create_access_token devuelve (token, jti))
        token_data = create_access_token(data={"sub": str(user.id)})
        return token_data[0]


async def simulate_sensor():
    token = await get_token()
    if not token:
        return

    url = f"{WS_URL}{token}"
    print(f"Conectando a {WS_URL}<token>...")
    
    try:
        async with websockets.connect(url) as websocket:
            print("Conectado exitosamente. Enviando datos cada 5 segundos...")
            
            # Base glucose value
            current_glucose = 110.0
            
            while True:
                # Variación aleatoria suave (Random walk)
                variation = random.uniform(-5.0, 5.0)
                current_glucose = max(40, min(300, current_glucose + variation))
                
                payload = {
                    "type": "glucose_reading",
                    "value": round(current_glucose, 1),
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
                
                await websocket.send(json.dumps(payload))
                print(f"Sent: {payload['value']} mg/dL")
                
                # Wait for response or just sleep
                try:
                    # Non-blocking wait for pong or connection update
                    response = await asyncio.wait_for(websocket.recv(), timeout=1.0)
                    # print(f"Received from server: {response}")
                except asyncio.TimeoutError:
                    pass
                
                await asyncio.sleep(4)
                
    except Exception as e:
        print(f"Error en la simulación: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(simulate_sensor())
    except KeyboardInterrupt:
        print("Simulación detenida.")
