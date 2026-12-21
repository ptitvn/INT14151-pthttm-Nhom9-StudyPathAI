"""Locust load testing script for local StudyPath AI benchmarking."""

from locust import HttpUser, between, task


class StudyPathUser(HttpUser):
    wait_time = between(0.5, 1.5)

    def on_start(self):
        self.headers = {"X-Study": "1"}
        self.client.post(
            "/api/auth/login",
            json={"identifier": "sinhvien", "password": "Study@123"},
            headers=self.headers,
        )

    @task(3)
    def health(self):
        self.client.get("/health")

    @task(2)
    def dashboard(self):
        self.client.get("/api/student/dashboard", headers=self.headers)

    @task(2)
    def subjects(self):
        self.client.get("/api/subjects?scope=shared", headers=self.headers)

    @task(1)
    def analyze(self):
        self.client.post(
            "/api/assessments/analyze",
            json={
                "subject_name": "Giải tích 1",
                "topic_name": "Đạo hàm",
                "g1": 6.0,
                "g2": 5.5,
                "grade_scale": "SCALE_10",
                "studytime": 2,
                "failures": 0,
                "absences": 1,
                "create_plan": False,
            },
            headers=self.headers,
        )
