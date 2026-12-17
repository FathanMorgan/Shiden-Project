from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_index_page():
    r = client.get("/")
    assert r.status_code == 200
    assert "SHIDEN" in r.text and "Periksa" in r.text


def test_docs_page():
    assert client.get("/docs").status_code == 200
