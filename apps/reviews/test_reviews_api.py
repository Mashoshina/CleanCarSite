import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.reviews.models import Review


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db
def test_review_list_is_newest_first_and_supports_limit(api_client):
    first = Review.objects.create(name="First", rating=4, comment="Old review")
    latest = Review.objects.create(name="Latest", rating=5, comment="New review")

    response = api_client.get(reverse("review-list"))
    limited = api_client.get(reverse("review-list"), {"limit": 1})

    assert response.status_code == 200
    assert [item["id"] for item in response.data] == [latest.id, first.id]
    assert [item["id"] for item in limited.data] == [latest.id]


@pytest.mark.django_db
@pytest.mark.parametrize("limit", ["invalid", "0", "-2"])
def test_review_list_rejects_invalid_limit(api_client, limit):
    response = api_client.get(reverse("review-list"), {"limit": limit})

    assert response.status_code == 400
    assert "limit" in response.data


@pytest.mark.django_db
def test_review_post_trims_name_and_returns_created_review(api_client):
    response = api_client.post(
        reverse("review-list"),
        {"name": "  Alex  ", "rating": 5, "comment": "Great service"},
        format="json",
    )

    assert response.status_code == 201
    assert response.data["name"] == "Alex"
    assert response.data["rating"] == 5
    assert Review.objects.get().name == "Alex"


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"name": "  ", "rating": 5, "comment": "Text"}, "name"),
        ({"name": "Alex", "rating": 0, "comment": "Text"}, "rating"),
        ({"name": "Alex", "rating": 6, "comment": "Text"}, "rating"),
    ],
)
def test_review_post_rejects_invalid_data(api_client, payload, field):
    response = api_client.post(reverse("review-list"), payload, format="json")

    assert response.status_code == 400
    assert field in response.data
    assert Review.objects.count() == 0