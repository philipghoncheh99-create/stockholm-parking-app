import pytest
import main


@pytest.fixture
def mock_segments(monkeypatch):

    # Simulerad gatudata med fyra segment.
    # Tre har olika regler, två delar samma regel.
    features = [
        {
            "properties": {
                "START_WEEKDAY": "Måndag",
                "START_TIME": 800,
                "END_TIME": 1600
            },
            "geometry": {
                "coordinates": [[18.01, 59.30], [18.02, 59.31]]
            }
        },
        {
            "properties": {
                "START_WEEKDAY": "Tisdag",
                "START_TIME": 900,
                "END_TIME": 1500
            },
            "geometry": {
                "coordinates": [[18.03, 59.32], [18.04, 59.33]]
            }
        },
        {
            "properties": {
                "START_WEEKDAY": "Fredag",
                "START_TIME": 800,
                "END_TIME": 1200
            },
            "geometry": {
                "coordinates": [[18.05, 59.34], [18.06, 59.35]]
            }
        },
        {
            "properties": {
                "START_WEEKDAY": "Fredag",
                "START_TIME": 800,
                "END_TIME": 1200
            },
            "geometry": {
                "coordinates": [[18.07, 59.36], [18.08, 59.37]]
            }
        }
    ]

    def fake_get_street_info(street):
        return {"all_features": features}

    # Bestäm vilken status varje veckodag ska få.
    statuses = {
        1: "red",
        2: "orange",
        5: "green"
    }

    def fake_get_parking_info(
        cleaning_day,
        start_hour,
        end_hour
    ):
        return {
            "status": "Teststatus",
            "status_class": statuses[cleaning_day],
            "cleaning_date": "21/12/2026",
            "move_date": "20/12/2026",
            "parking_allowed_again": None
        }

    monkeypatch.setattr(
        main,
        "get_street_info",
        fake_get_street_info
    )

    monkeypatch.setattr(
        main,
        "get_parking_info",
        fake_get_parking_info
    )


def test_multiple_segment_statuses(mock_segments):

    result = main.get_street("Testgatan")

    segments = result["segments"]

    assert len(segments) == 4

    assert [
        segment["status_class"]
        for segment in segments
    ] == ["red", "orange", "green", "green"]


def test_segment_rules_and_coordinates(mock_segments):

    result = main.get_street("Testgatan")

    segments = result["segments"]

    assert segments[0]["weekday"] == "måndag"
    assert segments[1]["weekday"] == "tisdag"
    assert segments[2]["weekday"] == "fredag"

    assert segments[0]["start_hour"] == 8
    assert segments[0]["end_hour"] == 16

    # GeoJSON använder longitude, latitude.
    # Leaflet använder latitude, longitude.
    assert segments[0]["coordinates"] == [
        [59.30, 18.01],
        [59.31, 18.02]
    ]

    # Segmenten ska ha olika koordinater.
    assert (
        segments[0]["coordinates"]
        != segments[1]["coordinates"]
    )


def test_multiple_rules_summary(mock_segments, monkeypatch):

    # Fånga resultatet som skickas till HTML-mallen.
    def fake_template_response(*, request, name, context):
        return context

    monkeypatch.setattr(
        main.templates,
        "TemplateResponse",
        fake_template_response
    )

    response = main.search_street(
        request=None,
        street="Testgatan"
    )

    result = response["result"]

    # Alla fyra segment ska finnas kvar.
    assert len(result["all_segments"]) == 4

    # Tre unika parkeringsregler.
    assert len(result["rules"]) == 3

    # Rött segment ska påverka gatans sammanfattning.
    assert result["status_class"] == "orange"

    assert "Parkeringsförbud" in result["status"]

    # Kontrollera att ingen regel dupliceras.
    rule_keys = [
        (
            rule["weekday"],
            rule["start_hour"],
            rule["end_hour"]
        )
        for rule in result["rules"]
    ]

    assert len(rule_keys) == len(set(rule_keys))