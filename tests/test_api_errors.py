from unittest.mock import Mock
from services import stockholm_api

import pytest
import requests

from fastapi.testclient import TestClient

import main


client = TestClient(
    main.app,
    raise_server_exceptions=False
)


@pytest.mark.parametrize(
    "api_error",
    [
        requests.exceptions.Timeout,
        requests.exceptions.ConnectionError,
    ]
)
def test_api_connection_errors(monkeypatch, api_error):

    def fake_get(*args, **kwargs):
        raise api_error("API kunde inte nås")

    monkeypatch.setattr(stockholm_api.requests, "get", fake_get)

    response = client.get(
        "/api/street",
        params={"street": "Fastlagsvägen"}
    )

    assert response.status_code == 503
    assert "detail" in response.json()


def test_api_server_error(monkeypatch):

    fake_response = Mock()

    fake_response.raise_for_status.side_effect = (
        requests.exceptions.HTTPError("500 Server Error")
    )

    monkeypatch.setattr(
        stockholm_api.requests,
        "get",
        lambda *args, **kwargs: fake_response
    )

    response = client.get(
        "/api/street",
        params={"street": "Fastlagsvägen"}
    )

    assert response.status_code == 502
    assert "detail" in response.json()


def test_invalid_json(monkeypatch):

    fake_response = Mock()

    fake_response.raise_for_status.return_value = None
    fake_response.json.side_effect = ValueError(
        "Invalid JSON"
    )

    monkeypatch.setattr(
        stockholm_api.requests,
        "get",
        lambda *args, **kwargs: fake_response
    )

    response = client.get(
        "/api/street",
        params={"street": "Fastlagsvägen"}
    )

    assert response.status_code == 502
    assert "detail" in response.json()


def test_street_not_found(monkeypatch):

    fake_response = Mock()

    fake_response.raise_for_status.return_value = None
    fake_response.json.return_value = {
        "features": []
    }

    monkeypatch.setattr(
        stockholm_api.requests,
        "get",
        lambda *args, **kwargs: fake_response
    )

    response = client.get(
        "/api/street",
        params={"street": "Okänd gata"}
    )

    assert response.status_code == 404
    assert "detail" in response.json()