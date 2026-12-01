import csv
import io
import time

from fastapi.testclient import TestClient

from backend.app import config
from backend.app.main import app


def test_demo_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB", tmp_path / "history.sqlite")
    monkeypatch.setattr(config, "ENABLED", False)
    with TestClient(app) as client:
        assert client.get("/api/config").json()["ready"] is False
        assert client.post("/api/experiments", json={"mode": "real"}).status_code == 503
        assert (
            client.post(
                "/api/experiments", json={}, headers={"Origin": "http://untrusted.invalid"}
            ).status_code
            == 403
        )
        response = client.post("/api/experiments", json={})
        assert response.status_code == 202
        url = "/api/experiments/" + response.json()["id"]
        for _ in range(100):
            if client.get(url).json()["status"] == "completo":
                break
            time.sleep(0.02)
        data = client.get(url + "/export/json").json()
        csvrows = list(csv.DictReader(io.StringIO(client.get(url + "/export/csv").text)))
        assert len(csvrows) == len(data["rows"]) == 2
        assert data["experiment"]["settings"]["mode"] == "demo"
        assert csvrows[1]["line"] == str(data["rows"][1]["line"])
        assert client.get(url + "/export/programas").status_code == 200
        assert (
            client.get(url + "/export/html").headers["content-disposition"].startswith("attachment")
        )
