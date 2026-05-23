from locust import HttpUser, task, between, events
from locust.runners import MasterRunner
import random
import json

API_BASE = "/api/v1"


class GlucoseUser(HttpUser):
    wait_time = between(3, 8)
    host = "https://empoderamientosaludable.com"

    def on_start(self):
        self.user_id = random.randint(1, 100)
        self.token = self._get_token()
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

    def _get_token(self) -> str:
        response = self.client.post(
            f"{API_BASE}/auth/token",
            json={"username": f"user_{self.user_id}@test.com", "password": "Test1234!"},
            catch_response=True,
        )
        if response.status_code == 200:
            return response.json().get("access_token", "")
        return ""

    @task(15)
    def read_glucose_history(self):
        self.client.get(
            f"{API_BASE}/glucose/history?days=7",
            headers=self.headers,
            name="/glucose/history"
        )

    @task(10)
    def add_glucose_reading(self):
        self.client.post(
            f"{API_BASE}/glucose/",
            json={
                "value": random.randint(70, 200),
                "datetime": "2024-01-15T10:30:00Z",
                "meal_context": random.choice(["fasting", "preprandial", "postprandial", "bedtime"]),
            },
            headers=self.headers,
            name="/glucose/ (POST)",
        )

    @task(8)
    def get_trends(self):
        self.client.get(
            f"{API_BASE}/glucose/trends?days=14",
            headers=self.headers,
            name="/glucose/trends"
        )

    @task(5)
    def get_predictions(self):
        self.client.get(
            f"{API_BASE}/predictions/glucose?horizon_minutes=30",
            headers=self.headers,
            name="/predictions/glucose"
        )

    @task(4)
    def get_ai_insights(self):
        self.client.post(
            f"{API_BASE}/ai/clinical-insights",
            json={"query": "cual es mi tendencia de glucosa?"},
            headers=self.headers,
            name="/ai/clinical-insights"
        )

    @task(4)
    def read_care_plan(self):
        self.client.get(
            f"{API_BASE}/care-plan/",
            headers=self.headers,
            name="/care-plan"
        )

    @task(3)
    def consent_check(self):
        self.client.get(
            f"{API_BASE}/consent/me",
            headers=self.headers,
            name="/consent/me"
        )

    @task(3)
    def get_observations(self):
        self.client.get(
            f"{API_BASE}/fhir/Observation",
            headers=self.headers,
            name="/fhir/Observation"
        )

    @task(2)
    def update_medications(self):
        self.client.get(
            f"{API_BASE}/medications/",
            headers=self.headers,
            name="/medications"
        )

    @task(1)
    def health_check(self):
        self.client.get("/health", name="/health")


class CGMDeviceUser(HttpUser):
    wait_time = between(1, 3)
    host = "https://empoderamientosaludable.com"

    def on_start(self):
        self.user_id = random.randint(101, 200)
        self._register_device()

    def _register_device(self):
        response = self.client.post(
            f"{API_BASE}/cgm/ingest",
            json={
                "device_type": random.choice(["dexcom_g6", "dexcom_g7", "freestyle_libre_2"]),
                "device_id": f"device_{self.user_id}_{random.randint(1000,9999)}",
                "readings": [
                    {
                        "value": random.randint(70, 200),
                        "timestamp": "2024-01-15T10:30:00Z",
                        "trend": random.choice(["flat", "rising", "falling", "stable"]),
                    }
                    for _ in range(5)
                ],
            },
            catch_response=True,
        )
        if response.status_code not in [200, 201]:
            response.failure(f"Device registration failed: {response.status_code}")

    @task(20)
    def ingest_cgm_reading(self):
        self.client.post(
            f"{API_BASE}/cgm/ingest",
            json={
                "device_type": "dexcom_g6",
                "device_id": f"device_{self.user_id}",
                "readings": [
                    {
                        "value": random.randint(60, 250),
                        "timestamp": "2024-01-15T10:30:00Z",
                        "trend": random.choice(["flat", "rising", "falling", "stable"]),
                    }
                ],
            },
            name="/cgm/ingest"
        )


@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    print("Load test starting...")
    print(f"Target: {environment.host}")


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    print("Load test finished.")
    stats = environment.stats
    print(f"Total requests: {stats.total.num_requests}")
    print(f"Total failures: {stats.total.num_failures}")
    print(f"Average response time: {stats.total.avg_response_time:.2f}ms")