"""Tests that GitHub Actions runs before every deploy. If one fails, nothing is deployed."""

import app as hello

client = hello.app.test_client()


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_homepage_shows_name():
    response = client.get("/")
    assert response.status_code == 200
    assert hello.NAME in response.get_data(as_text=True)


def test_quote():
    response = client.get("/api/quote")
    assert response.status_code == 200
    assert response.get_json()["quote"] in hello.QUOTES
