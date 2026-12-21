"""Unit tests for dispatch domain entities, zone polygon containment, and offer expiry."""

from datetime import UTC, datetime, timedelta

import pytest

from mobility_api.modules.dispatch.domain.models import (
    DispatchOffer,
    OfferStatus,
    Rider,
    RiderShift,
    ServiceZone,
    ShiftStatus,
)
from zippo_shared.domain.exceptions import ConflictError, ForbiddenError
from zippo_shared.domain.value_objects import GeoPoint, Money, uuid7


def test_unverified_rider_cannot_start_shift() -> None:
    rider = Rider(id=uuid7(), user_id=uuid7(), full_name="Kuya Bong")
    with pytest.raises(ForbiddenError):
        rider.assert_eligible_for_shift()
    rider.verify()
    rider.assert_eligible_for_shift()


def test_service_zone_polygon_containment() -> None:
    central_olongapo = ServiceZone(
        id=uuid7(),
        name="Central Olongapo",
        base_fee=Money.from_pesos(60),
        polygon=[
            (14.825, 120.275),
            (14.845, 120.275),
            (14.845, 120.295),
            (14.825, 120.295),
        ],
    )
    assert central_olongapo.contains(GeoPoint(14.835, 120.283))
    assert not central_olongapo.contains(GeoPoint(14.900, 120.320))


def test_dispatch_offer_timeout_and_shift_end() -> None:
    now = datetime(2026, 11, 28, 8, 0, tzinfo=UTC)
    offer = DispatchOffer(
        id=uuid7(),
        order_id=uuid7(),
        rider_id=uuid7(),
        expires_at=now + timedelta(seconds=45),
    )
    with pytest.raises(ConflictError):
        offer.accept(now + timedelta(seconds=46))
    assert offer.status == OfferStatus.EXPIRED

    shift = RiderShift(id=uuid7(), rider_id=uuid7(), status=ShiftStatus.ONLINE, started_at=now)
    shift.end(now + timedelta(hours=4))
    assert not shift.is_active
