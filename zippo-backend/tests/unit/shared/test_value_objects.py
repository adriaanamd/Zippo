"""Unit tests for shared kernel value objects and exceptions."""

from datetime import UTC, datetime, timedelta

import pytest

from zippo.shared.domain.exceptions import BudgetViolationError, DomainError
from zippo.shared.domain.value_objects import GeoPoint, Money, TimeWindow, uuid7


def test_uuid7_version_and_monotonic_timestamp() -> None:
    u1 = uuid7()
    u2 = uuid7()
    assert u1.version == 7
    assert u2.version == 7
    assert u1 != u2
    assert (u1.int >> 80) <= (u2.int >> 80)


def test_money_centavos_arithmetic_and_bps() -> None:
    m1 = Money.from_pesos(480)
    m2 = Money(centavos=6000)
    assert m1.centavos == 48_000
    assert (m1 + m2).pesos == 540.0
    assert (m1 - m2).centavos == 42_000
    assert (m1 * 2).centavos == 96_000
    assert m1.percentage_bps(1200).centavos == 5_760
    assert m2 < m1


def test_money_rejects_non_int_and_unsupported_currency() -> None:
    with pytest.raises(ValueError):
        Money(centavos=12.5)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        Money(centavos=100, currency="USD")


def test_geopoint_haversine_olongapo() -> None:
    bajac = GeoPoint(lat=14.8350, lng=120.2830)
    barretto = GeoPoint(lat=14.8535, lng=120.2640)
    dist = bajac.haversine_km(barretto)
    assert 2.0 < dist < 4.0


def test_time_window_contains_and_overlaps() -> None:
    t0 = datetime(2026, 11, 28, 6, 0, tzinfo=UTC)
    w1 = TimeWindow(start=t0, end=t0 + timedelta(hours=1))
    w2 = TimeWindow(start=t0 + timedelta(minutes=30), end=t0 + timedelta(hours=2))
    assert w1.duration_minutes == 60
    assert w1.contains(t0 + timedelta(minutes=15))
    assert w1.overlaps(w2)


def test_domain_exception_metadata() -> None:
    err = BudgetViolationError("Item exceeds budget", details={"budget": 50000})
    assert isinstance(err, DomainError)
    assert err.status_code == 422
    assert err.details["budget"] == 50000
