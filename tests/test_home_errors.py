import pytest
from fastapi import HTTPException

import main


@pytest.fixture
def mock_template(monkeypatch):

    # Fånga datan som skickas till index.html
    def fake_template_response(*, request, name, context):
        return context

    monkeypatch.setattr(
        main.templates,
        "TemplateResponse",
        fake_template_response
    )


@pytest.mark.parametrize(
    "status_code, expected_message",
    [
        (
            404,
            "Gatan hittades inte. Kontrollera stavningen."
        ),
        (
            503,
            "Parkeringstjänsten är tillfälligt otillgänglig."
        ),
        (
            502,
            "Kunde inte hämta tillförlitlig parkeringsinformation."
        ),
    ]
)
def test_home_error_messages(
    monkeypatch,
    mock_template,
    status_code,
    expected_message
):

    def fake_get_street(street):
        raise HTTPException(
            status_code=status_code,
            detail="Simulerat API-fel"
        )

    monkeypatch.setattr(
        main,
        "get_street",
        fake_get_street
    )

    response = main.search_street(
        request=None,
        street="Testgatan"
    )

    result = response["result"]

    assert result["status"] == expected_message
    assert result["status_class"] == "error"

    # Inga parkeringsuppgifter får visas vid fel
    assert result["all_segments"] == []
    assert result["rules"] == []