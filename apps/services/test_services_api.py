import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.services.models import Service


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def services(db):
    return [
        Service.objects.create(
            name="Truck wash",
            price="500.00",
            service_type=Service.ServiceType.STAFF_SERVICE,
            vehicle_type=Service.VehicleType.TRUCK,
        ),
        Service.objects.create(
            name="Quick wash",
            price="100.00",
            service_type=Service.ServiceType.SELF_SERVICE,
            vehicle_type=Service.VehicleType.PASSENGER_CAR,
        ),
        Service.objects.create(
            name="Full wash",
            price="300.00",
            service_type=Service.ServiceType.STAFF_SERVICE,
            vehicle_type=Service.VehicleType.PASSENGER_CAR,
        ),
    ]


@pytest.mark.django_db
def test_service_list_is_sorted_and_returns_public_fields(api_client, services):
    response = api_client.get(reverse("service-list"))

    assert response.status_code == 200
    assert [item["name"] for item in response.data] == [
        "Full wash",
        "Quick wash",
        "Truck wash",
    ]
    assert response.data[0]["price"] == "300.00"
    assert "slug" not in response.data[0]


@pytest.mark.django_db
@pytest.mark.parametrize(
    "service_type",
    [
        Service.ServiceType.SELF_SERVICE,
        Service.ServiceType.STAFF_SERVICE,
    ],
)
def test_service_list_filters_by_service_type(api_client, services, service_type):
    response = api_client.get(reverse("service-list"), {"type": service_type})

    assert response.status_code == 200
    assert all(item["service_type"] == service_type for item in response.data)


@pytest.mark.django_db
def test_service_list_rejects_unknown_service_type(api_client):
    response = api_client.get(reverse("service-list"), {"type": "unknown"})

    assert response.status_code == 400
    assert "type" in response.data