"""Run with python -m unittest on a dedicated test database."""

import os, tempfile, unittest, secrets
from pathlib import Path
from fastapi.testclient import TestClient

tmp = tempfile.TemporaryDirectory()
os.environ.setdefault("DATABASE_URL", "sqlite:///" + str(Path(tmp.name) / "test.db"))
os.environ["DEMO"] = "1"
from app import app, report


class Smoke(unittest.TestCase):
    def test_models(self):
        self.assertEqual(len(report["rows"]), 4)
        self.assertEqual(
            max(report["rows"], key=lambda x: x["cv"])["name"], report["best"]
        )
        for m in report["rows"]:
            self.assertGreater(m["cv"], 0.65)
            self.assertEqual(sum(map(sum, m["matrix"])), 79)

    def test_flow(self):
        with TestClient(app, headers={"x-study": "1"}) as c:

            def login(name):
                self.assertEqual(
                    c.post(
                        "/api/login", json={"login": name, "password": "Study@123"}
                    ).status_code,
                    200,
                )

            def home():
                return c.get("/api/home").json()

            self.assertEqual(c.get("/api/home").status_code, 401)
            name = "sv" + secrets.token_hex(4)
            new = {"login": name, "password": "Study@123", "name": "Test user"}
            self.assertEqual(c.post("/api/register", json=new).status_code, 200)
            self.assertEqual(c.post("/api/register", json=new).status_code, 409)
            login(name)
            self.assertEqual(home()["history"], [])
            self.assertEqual(c.put("/api/role/dong?role=advisor").status_code, 403)
            profile = c.post(
                "/api/import",
                content=Path("static/mau.xlsx").read_bytes(),
                headers={"Content-Type": "application/octet-stream"},
            ).json()
            self.assertEqual(profile["topic"], "Đạo hàm")
            self.assertEqual(
                c.post("/api/analyze", json={**profile, "g1": 11}).status_code, 422
            )
            result = c.post("/api/analyze", json=profile).json()
            self.assertEqual(len(result["plan"]), 4)
            rid = str(result["id"])
            progress = "/api/progress/" + rid + "/0?checked=true"
            self.assertEqual(c.put(progress).json(), [0])
            url = "/api/feedback/" + rid
            form = {"note": "Ôn tập", "task": "Chữa bài 1"}
            self.assertEqual(c.put(url, json=form).status_code, 403)
            login("dong")
            self.assertEqual(c.put(progress).status_code, 403)
            self.assertNotIn(name, c.get("/api/export").text)
            login("gv")
            self.assertEqual(c.put(url, json=form).status_code, 200)
            login(name)
            a = home()["history"][0]
            self.assertEqual(
                (a["done"], a["note"], a["plan"][0]), ([], "Ôn tập", "Chữa bài 1")
            )
            self.assertTrue(a["exercise"])
            login("admin")
            self.assertTrue(home()["accounts"])
            self.assertEqual(
                c.put("/api/role/" + name + "?role=advisor").status_code, 200
            )
            self.assertIn("study_requests", c.get("/metrics").text)
            c.post("/api/logout")
            self.assertEqual(c.get("/api/home").status_code, 401)
