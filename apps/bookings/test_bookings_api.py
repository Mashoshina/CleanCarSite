from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.bookings.models import Booking
from apps.locations.models import sLocation


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def location(db):
    return Location.objects.create(
        location_type=Location.LocationType.BOTH,
        phone="+79991234567",
        address="Booking test location",
        latitude=55.160000,
        longitude=61.400000,
    )


def valid_booking_payload(location, **overrides):
    payload = {
        "location": location.pk,
        "client_name": "Test Client",
        "client_phone": "+79991234567",
        "booking_date": (timezone.localdate() + timedelta(days=1)).isoformat(),
        "booking_time": "10:00",
        "booking_type": Booking.BookingType.SELF_SERVICE,
    }
    return {**payload, **overrides}


@pytest.mark.django_db
def test_booking_create_returns_safe_public_data(api_client, location):
    response = api_client.post(
        reverse("booking-list-create"),
        valid_booking_payload(location),
        format="json",
    )

    assert response.status_code == 201
    assert response.data["location_address"] == location.address
    assert response.data["booking_type"] == Booking.BookingType.SELF_SERVICE
    assert "client_name" not in response.data
    assert "client_phone" not in response.data
    booking = Booking.objects.get()
    assert booking.client_name == "Test Client"
    assert booking.confirmation_status == Booking.ConfirmationStatus.NOT_CONFIRMED


@pytest.mark.django_db
def test_booking_create_rejects_invalid_or_unavailable_requests(
    api_client, location
):
    past = valid_booking_payload(
        location,
        booking_date=(timezone.localdate() - timedelta(days=1)).isoformat(),
    )
    unsupported_type = Location.objects.create(
        location_type=Location.LocationType.SELF_SERVICE,
        phone="+79991234568",
        address="Self service only",
        latitude=55.160000,
        longitude=61.400000,
    )
    inactive = Location.objects.create(
        location_type=Location.LocationType.BOTH,
        phone="+79991234569",
        address="Inactive booking location",
        latitude=55.160000,
        longitude=61.400000,
        is_active=False,
    )

    past_response = api_client.post(
        reverse("booking-list-create"), past, format="json"
    )
    unsupported_response = api_client.post(
        reverse("booking-list-create"),
        valid_booking_payload(
            unsupported_type,
            booking_type=Booking.BookingType.STAFF_SERVICE,
        ),
        format="json",
    )
    inactive_response = api_client.post(
        reverse("booking-list-create"),
        valid_booking_payload(inactive),
        format="json",
    )

    assert past_response.status_code == 400
    assert "booking_date" in past_response.data
    assert unsupported_response.status_code == 400
    assert "booking_type" in unsupported_response.data
    assert inactive_response.status_code == 400
    assert "location" in inactive_response.data
    assert Booking.objects.count() == 0


@pytest.mark.django_db
def test_booking_create_rejects_non_hour_start_and_conflicting_slot(
    api_client, location
):
    invalid_time = api_client.post(
        reverse("booking-list-create"),
        valid_booking_payload(location, booking_time="10:30"),
        format="json",
    )
    created = api_client.post(
        reverse("booking-list-create"),
        valid_booking_payload(location),
        format="json",
    )
    duplicate = api_client.post(
        reverse("booking-list-create"),
        valid_booking_payload(location),
        format="json",
    )

    assert invalid_time.status_code == 400
    assert "booking_time" in invalid_time.data
    assert created.status_code == 201
    assert duplicate.status_code == 400
    assert "booking_time" in duplicate.data
    assert Booking.objects.count() == 1


@pytest.mark.django_db
def test_booking_list_requires_location_and_date_and_filters_time(
    api_client, location
):
    booking_date = timezone.localdate() + timedelta(days=1)
    first = Booking.objects.create(
        location=location,
        client_name="First",
        client_phone="+79991234567",
        booking_date=booking_date,
        booking_time="10:00",
        booking_type=Booking.BookingType.SELF_SERVICE,
    )
    second = Booking.objects.create(
        location=location,
        client_name="Second",
        client_phone="+79991234568",
        booking_date=booking_date,
        booking_time="13:00",
        booking_type=Booking.BookingType.STAFF_SERVICE,
    )
    url = reverse("booking-list-create")
    missing = api_client.get(url, {"location": location.pk})
    all_bookings = api_client.get(
        url,
        {"location": location.pk, "date": booking_date.isoformat()},
    )
    overlapping = api_client.get(
        url,
        {
            "location": location.pk,
            "date": booking_date.isoformat(),
            "time": "10:30",
        },
    )

    assert missing.status_code == 400
    assert [item["id"] for item in all_bookings.data] == [first.id, second.id]
    assert [item["id"] for item in overlapping.data] == [first.id]
    assert "client_name" not in overlapping.data[0]


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("params", "error_key"),
    [
        ({"location": "nope", "date": "2027-01-01"}, "detail"),
        ({"location": "1", "date": "tomorrow"}, "detail"),
        ({"location": "1", "date": "2027-01-01", "time": "late"}, "detail"),
    ],
)
def test_booking_list_rejects_malformed_query_parameters(
    api_client, params, error_key
):
    response = api_client.get(reverse("booking-list-create"), params)

    assert response.status_code == 400
    assert error_key in response.data


@pytest.mark.django_db
def test_booking_delete_is_admin_only(api_client, location):
    booking = Booking.objects.create(
        location=location,
        client_name="Client",
        client_phone="+79991234567",
        booking_date=timezone.localdate() + timedelta(days=1),
        booking_time="10:00",
        booking_type=Booking.BookingType.SELF_SERVICE,
    )
    url = reverse("booking-delete", kwargs={"pk": booking.pk})

    assert api_client.delete(url).status_code == 403
    assert Booking.objects.filter(pk=booking.pk).exists()

    admin = get_user_model().objects.create_user(
        username="admin",
        password="test-password",
        is_staff=True,
    )
    api_client.force_authenticate(user=admin)
    response = api_client.delete(url)

    assert response.status_code == 204
    assert not Booking.objects.filter(pk=booking.pk).exists()