from services import parking
from datetime import datetime
import pytest

import main


@pytest.mark.parametrize(
    "test_time, expected_status",
    [
        # Dagen innan städning
        (datetime(2026, 12, 16, 12, 0), "orange"),

        # Städningsdagen före start
        (datetime(2026, 12, 17, 7, 59), "orange"),

        # Exakt när förbudet börjar
        (datetime(2026, 12, 17, 8, 0), "red"),

        # Under parkeringsförbudet
        (datetime(2026, 12, 17, 12, 0), "red"),

        # Precis före sluttiden
        (datetime(2026, 12, 17, 15, 59), "red"),

        # Exakt när förbudet slutar
        (datetime(2026, 12, 17, 16, 0), "green"),

        # Efter parkeringsförbudet
        (datetime(2026, 12, 17, 17, 0), "green"),
    ]
)
def test_parking_status(
    monkeypatch,
    test_time,
    expected_status
):

    class FakeDatetime(datetime):

        @classmethod
        def now(cls):
            return test_time

    monkeypatch.setattr(
        parking,
        "datetime",
        FakeDatetime
    )

    result = parking.get_parking_info(
        cleaning_day=4,
        start_hour=8,
        end_hour=16
    )

    assert result["status_class"] == expected_status


def test_next_cleaning_after_end(monkeypatch):

    class FakeDatetime(datetime):

        @classmethod
        def now(cls):
            return datetime(2026, 12, 17, 17, 0)

    monkeypatch.setattr(parking, "datetime", FakeDatetime)

    result = parking.get_parking_info(
        cleaning_day=4,
        start_hour=8,
        end_hour=16
    )

    assert result["cleaning_date"] == "24/12/2026"
    assert result["move_date"] == "23/12/2026"
    assert result["status_class"] == "green"


def test_parking_allowed_again(monkeypatch):

    class FakeDatetime(datetime):

        @classmethod
        def now(cls):
            return datetime(2026, 12, 17, 10, 0)

    monkeypatch.setattr(parking, "datetime", FakeDatetime)

    result = parking.get_parking_info(
        cleaning_day=4,
        start_hour=8,
        end_hour=16
    )

    assert result["parking_allowed_again"] == "Idag 16:00"
    assert result["status_class"] == "red"