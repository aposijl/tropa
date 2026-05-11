"""
Load test for Tropa API.
Simulates realistic user behaviour: list routes, get recommendations, view a single route.
"""
import json
from locust import HttpUser, task, between, events

EMAIL = "test@test.com"
PASSWORD = "testpass123"


class TropaUser(HttpUser):
    wait_time = between(0.5, 1.5)
    token: str = ""
    route_ids: list[str] = []

    def on_start(self):
        r = self.client.post(
            "/api/auth/login",
            json={"email": EMAIL, "password": PASSWORD},
            name="/api/auth/login",
        )
        if r.status_code == 200:
            self.token = r.json().get("access_token", "")
        # Pre-load route IDs once per user
        r2 = self.client.get("/api/routes/", name="/api/routes/")
        if r2.status_code == 200:
            self.route_ids = [rt["id"] for rt in r2.json()]

    def _auth(self):
        return {"Authorization": f"Bearer {self.token}"}

    @task(3)
    def list_routes(self):
        self.client.get("/api/routes/", name="/api/routes/")

    @task(2)
    def get_recommendations(self):
        self.client.post(
            "/api/routes/recommend",
            json={"planned_date": "2026-07-15"},
            headers=self._auth(),
            name="/api/routes/recommend",
        )

    @task(1)
    def get_single_route(self):
        if self.route_ids:
            rid = self.route_ids[0]
            self.client.get(f"/api/routes/{rid}", name="/api/routes/[id]")
