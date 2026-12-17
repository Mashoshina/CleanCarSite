from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.bookings.models import Booking
from apps.locations.models import Location


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def location(db):
    return Location.objects.create(
        location_type=Location.LocationType.BOTH,
        phone="+79991234567",
        address="Chelyabinsk, Lenin Street, 10",
        latitude=55.160000,
        longitude=61.400000,
    )


@pytest.mark.django_db
def test_location_list_returns_active_locations_and_available_booking_types(
    api_client, location
):
    inactive = Location.objects.create(
        location_type=Location.LocationType.SELF_SERVICE,
        phone="+79991234568",
        address="Inactive location",
        latitude=55.160000,
        longitude=61.400000,
        is_active=False,
    )

    response = api_client.get(reverse("location-list"))

    assert response.status_code == 200
    assert [item["id"] for item in response.data] == [location.id]
    assert response.data[0]["available_booking_types"] == [
        Location.LocationType.SELF_SERVICE,
        Location.LocationType.STAFF_SERVICE,
    ]
    assert "available_times" in response.data[0]
    assert inactive.id not in [item["id"] for item in response.data]


@pytest.mark.django_db
def test_location_list_filters_by_supported_type_query_and_date(
    api_client, location
):
    self_service = Location.objects.create(
        location_type=Location.LocationType.SELF_SERVICE,
        phone="+79991234568",
        address="Chelyabinsk, Central Street, 5",
        latitude=55.160000,
        longitude=61.400000,
    )
    date = (timezone.localdate() + timedelta(days=1)).isoformat()

    response = api_client.get(
        reverse("location-list"),
        {"type": "self_service", "q": "central", "date": date},
    )

    assert response.status_code == 200
    assert [item["id"] for item in response.data] == [self_service.id]


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("params", "error_key"),
    [
        ({"type": "invalid"}, "type"),
        ({"date": "tomorrow"}, "date"),
    ],
)
def test_location_list_rejects_invalid_filters(api_client, params, error_key):
    response = api_client.get(reverse("location-list"), params)

    assert response.status_code == 400
    assert error_key in response.data


@pytest.mark.django_db
def test_location_detail_and_search_return_only_active_locations(
    api_client, location
):
    detail = api_client.get(
        reverse("location-detail", kwargs={"slug": location.slug})
    )
    search = api_client.get(reverse("location-search"), {"q": "lenin"})
    missing = api_client.get(
        reverse("location-detail", kwargs={"slug": "missing-location"})
    )
    short_search = api_client.get(reverse("location-search"), {"q": "x"})

    assert detail.status_code == 200
    assert detail.data["address"] == location.address
    assert [item["id"] for item in search.data] == [location.id]
    assert missing.status_code == 404
    assert short_search.status_code == 400


@pytest.mark.django_db
def test_location_available_times_exclude_booked_hour(api_client, location):
    booking_date = timezone.localdate() + timedelta(days=1)
    Booking.objects.create(
        location=location,
        client_name="Test Client",
        client_phone="+79991234567",
        booking_date=booking_date,
        booking_time="10:00",
        booking_type=Booking.BookingType.SELF_SERVICE,
    )

    response = api_client.get(
        reverse("location-list"),
        {"date": booking_date.isoformat()},
    )

    assert response.status_code == 200
    assert "09:00" in response.data[0]["available_times"]
    assert "10:00" not in response.data[0]["available_times"]
    assert "11:00" in response.data[0]["available_times"]