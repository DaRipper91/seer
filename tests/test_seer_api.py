import importlib.util
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


def _load_seer_api():
    api_path = Path(__file__).resolve().parents[1] / "scripts" / "seer-api.py"
    spec = importlib.util.spec_from_file_location("seer_api", api_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_default_bind_is_loopback(monkeypatch):
    mod = _load_seer_api()
    monkeypatch.delenv("SEER_API_HOST", raising=False)
    monkeypatch.delenv("SEER_API_PORT", raising=False)
    monkeypatch.delenv("SEER_API_TOKEN", raising=False)
    assert mod.resolve_bind_config() == ("127.0.0.1", 8888)


def test_non_loopback_bind_requires_token(monkeypatch):
    mod = _load_seer_api()
    monkeypatch.setenv("SEER_API_HOST", "0.0.0.0")
    monkeypatch.delenv("SEER_API_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="SEER_API_TOKEN"):
        mod.resolve_bind_config()

    monkeypatch.setenv("SEER_API_TOKEN", "s3cr3t")
    assert mod.resolve_bind_config() == ("0.0.0.0", 8888)


def test_token_enforcement_when_configured(monkeypatch, tmp_path):
    mod = _load_seer_api()
    db_path = tmp_path / "seer.db"
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE scripts (name TEXT, description TEXT, tags TEXT, path TEXT, run_count INT)")
    conn.commit()
    conn.close()
    monkeypatch.setattr(mod, "DB_PATH", str(db_path))
    monkeypatch.setenv("SEER_API_TOKEN", "top-secret")

    client = TestClient(mod.app)
    assert client.get("/scripts").status_code == 401
    assert client.get("/scripts", headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert client.get("/scripts", headers={"Authorization": "Bearer top-secret"}).status_code == 200
    assert client.get("/scripts", headers={"X-Seer-Token": "top-secret"}).status_code == 200
    assert client.post("/execute", json={"path": "/nonexistent"}).status_code == 401
    assert (
        client.post(
            "/execute",
            json={"path": "/nonexistent"},
            headers={"Authorization": "Bearer top-secret"},
        ).status_code
        == 404
    )
