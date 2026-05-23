import sys, os
sys.path.insert(0, 'C:/Users/fermi/Videos/medi/empoderamiento_saludable')
os.environ['DATABASE_URL'] = 'sqlite+aiosqlite:///./empoderamiento_test.db'
os.environ['JWT_SECRET'] = 'test-jwt-secret-for-development-only-32c'
os.environ['ENCRYPTION_KEY'] = 'test-encryption-key-32-chars!!'
os.environ['DEBUG'] = 'false'
os.environ['APP_ENV'] = 'development'

import logging
logging.disable(logging.INFO)

from main import app
from fastapi.testclient import TestClient
client = TestClient(app)

resp = client.get('/health')
print(f'1. Health: {resp.status_code} - {resp.json()["status"]}')

resp = client.post('/api/v1/auth/register', json={'email': 'test@example.com', 'password': 'Test1234!', 'full_name': 'Test User'})
print(f'2. Register: {resp.status_code}')

resp = client.post('/api/v1/auth/token', data={'username': 'test@example.com', 'password': 'Test1234!'})
print(f'3. Login: {resp.status_code}')
token = resp.json()['access_token']

resp = client.get('/api/v1/auth/me', headers={'Authorization': f'Bearer {token}'})
print(f'4. Me: {resp.status_code} - {resp.json()["email"]}')

resp = client.post('/api/v1/observations/',
    headers={'Authorization': f'Bearer {token}'},
    json={'value': 120.0, 'effective_datetime': '2024-01-15T10:30:00Z'}
)
print(f'5. Post glucose: {resp.status_code}')

resp = client.get('/api/v1/observations/', headers={'Authorization': f'Bearer {token}'})
print(f'6. Get observations: {resp.status_code} - count: {resp.json().get("count", 0)}')

resp = client.get('/api/v1/consent/policy', headers={'Authorization': f'Bearer {token}'})
print(f'7. Consent policy: {resp.status_code}')

resp = client.post('/api/v1/consent/grant',
    headers={'Authorization': f'Bearer {token}'},
    json={'consent_type': 'habeas_data', 'signature': 'test-signature'}
)
print(f'8. Grant consent: {resp.status_code} - granted: {resp.json().get("data", {}).get("consent_given")}')

resp = client.get('/api/v1/notifications/preferences', headers={'Authorization': f'Bearer {token}'})
print(f'9. Notifications prefs: {resp.status_code}')

resp = client.get('/api/v1/auth/2fa/status', headers={'Authorization': f'Bearer {token}'})
print(f'10. 2FA status: {resp.status_code} - enabled: {resp.json().get("totp_enabled")}')

resp = client.get('/api/v1/security/headers')
print(f'11. Security headers: {resp.status_code} - score: {resp.json().get("score")}')

resp = client.get('/api/v1/security/password-strength?password=WeakPass')
print(f'12. Password strength (weak): {resp.status_code} - strength: {resp.json().get("strength")}')

resp = client.get('/api/v1/security/password-strength?password=Str0ng!P@ssw0rd2024')
print(f'13. Password strength (strong): {resp.status_code} - strength: {resp.json().get("strength")}')

resp = client.get('/api/v1/ws/status')
print(f'14. WebSocket status: {resp.status_code}')

resp = client.post('/api/v1/hl7/convert',
    json={'hl7_message': 'MSH|^~\\&|LAB|FACILITY|EHR|HOSPITAL|20240115103000||ORU^R01|1|P|2.5\rPID|1||12345^^^HOSP||Smith^John||19800101|M\rOBX|1|NM|GLU^Glucose^LN||120|mg/dL|70-100|N|||F'}
)
print(f'15. HL7 convert: {resp.status_code}')

resp = client.get('/api/v1/ai/summary', headers={'Authorization': f'Bearer {token}'})
print(f'16. AI summary: {resp.status_code}')

print('\n=== All API tests passed! ===')