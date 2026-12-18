from datetime import date, timedelta

import pytest
from django.core.exceptions import ValidationError

from apps.announcements.models import Announcement
from apps.locations.models import Location
from apps.promotions.models import Promotion
from apps.responses.models import Response as VacancyResponse
from apps.reviews.models import Review
from apps.services.models import Service
from apps.stop_locations.models import StopLocation
from apps.vacancies.models import Vacancy


@pytest.fixture
def location(db):
    return Location.objects.create(
        location_type=Location.LocationType.BOTH,
        phone="+79991234567",
        address="Model test location",
        latitude=55.160000,
        longitude=61.400000,
    )


def test_location_generates_unique_slug_from_address(db):
    first = Location.objects.create(
        location_type=Location.LocationType.BOTH,
        phone="+79991234567",
        address="Wash on Central Street",
        latitude=55.160000,
        longitude=61.400000,
    )
    second = Location.objects.create(
        location_type=Location.LocationType.BOTH,
        phone="+79991234568",
        address="Wash on Central Street",
        latitude=55.160000,
        longitude=61.400000,
    )

    assert first.slug == "wash-on-central-street"
    assert second.slug == "wash-on-central-street-2"


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("model", "fields", "expected_slug"),
    [
        (
            Service,
            {
                "name": "Quick Wash",
                "price": "100.00",
                "service_type": Service.ServiceType.SELF_SERVICE,
                "vehicle_type": Service.VehicleType.PASSENGER_CAR,
            },
            "quick-wash",
        ),
        (
            Promotion,
            {
                "title": "Summer Offer",
                "conditions": "For all bookings",
                "discount_percent": 10,
            },
            "summer-offer",
        ),
        (
            Vacancy,
            {
                "name": "Wash Operator",
                "schedule": Vacancy.Schedule.FIVE_TWO,
                "salary": 50000,
                "experience": Vacancy.Experience.NO_EXPERIENCE,
                "description": "Work at a car wash",
                "requirements": "Reliable",
                "conditions": "Official employment",
            },
            "wash-operator",
        ),
    ],
)
def test_slugged_models_generate_slug(model, fields, expected_slug):
    instance = model.objects.create(**fields)

    assert instance.slug == expected_slug


@pytest.mark.django_db
def test_stop_location_rejects_reversed_and_overlapping_periods(location):
    start = date.today() + timedelta(days=1)
    first = StopLocation.objects.create(
        location=location,
        start_date=start,
        end_date=start + timedelta(days=2),
    )

    with pytest.raises(ValidationError, match="не должны пересекаться"):
        StopLocation.objects.create(
            location=location,
            start_date=start + timedelta(days=1),
            end_date=start + timedelta(days=3),
        )

    with pytest.raises(ValidationError):
        StopLocation.objects.create(
            location=location,
            start_date=start + timedelta(days=5),
            end_date=start + timedelta(days=4),
        )

    assert StopLocation.objects.count() == 1
    assert str(first).startswith(str(location))


@pytest.mark.django_db
def test_response_model_validates_email_domain_and_phone(location):
    vacancy = Vacancy.objects.create(
        name="Operator",
        schedule=Vacancy.Schedule.FIVE_TWO,
        salary=50000,
        experience=Vacancy.Experience.NO_EXPERIENCE,
        description="Description",
        requirements="Requirements",
        conditions="Conditions",
    )
    response = VacancyResponse(
        vacancy=vacancy,
        name="Alex",
        phone="+7 (999) 123-45-67",
        email="alex@example.ru",
    )
    response.full_clean()
    assert "Alex" in str(response)

    response.email = "alex@example.org"
    with pytest.raises(ValidationError):
        response.full_clean()


@pytest.mark.django_db
def test_models_string_representations_and_review_rating_validation(location):
    announcement = Announcement.objects.create(
        title="Notice",
        content="Site notice",
    )
    review = Review(name="Alex", rating=5, comment="Excellent")
    assert str(announcement) == "Notice"
    assert str(review) == "Alex — 5/5"

    invalid_review = Review(name="Alex", rating=6, comment="Invalid")
    with pytest.raises(ValidationError):
        invalid_review.full_clean()