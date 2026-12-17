from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_index_page():
    r = client.get("/")
    assert r.status_code == 200
    assert "SHIDEN" in r.text and "Periksa" in r.text and 'id="play"' in r.text


def test_docs_page():
    assert client.get("/docs").status_code == 200


def test_strings_same_keys():
    from app.i18n import STRINGS

    assert STRINGS["id"].keys() == STRINGS["en"].keys()


def test_language_switch():
    c = TestClient(app)
    r = c.get("/?lang=en", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/"
    assert "lang=en" in r.headers["set-cookie"]
    r = c.get("/")
    assert '<html lang="en">' in r.text and "Check a message" in r.text and "Play" in r.text

    c.get("/?lang=xx")  # nilai asing jatuh ke bahasa Indonesia
    r = c.get("/")
    assert "Periksa pesan" in r.text and "Mulai" in r.text and "Play" not in r.text
