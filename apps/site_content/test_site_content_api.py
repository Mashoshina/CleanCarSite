import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.site_content.models import (
    AboutUsBullet,
    AboutUsFeature,
    AboutUsSection,
)


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db
def test_about_us_returns_published_section_with_sorted_nested_content(api_client):
    AboutUsSection.objects.create(title="Unpublished", is_published=False)
    section = AboutUsSection.objects.create(
        title="About CleanCar",
        subtitle="Subtitle",
        description="Description",
    )
    late_bullet = AboutUsBullet.objects.create(
        section=section,
        text="Later",
        sort_order=2,
    )
    first_bullet = AboutUsBullet.objects.create(
        section=section,
        text="First",
        sort_order=1,
    )
    AboutUsFeature.objects.create(
        section=section,
        title="Second",
        description="Feature 2",
        sort_order=2,
    )
    AboutUsFeature.objects.create(
        section=section,
        title="First",
        description="Feature 1",
        sort_order=1,
    )

    response = api_client.get(reverse("about-us"))

    assert response.status_code == 200
    assert response.data["title"] == "About CleanCar"
    assert [item["id"] for item in response.data["bullets"]] == [
        first_bullet.id,
        late_bullet.id,
    ]
    assert [item["title"] for item in response.data["features"]] == [
        "First",
        "Second",
    ]


@pytest.mark.django_db
def test_about_us_returns_404_when_no_section_is_published(api_client):
    AboutUsSection.objects.create(title="Draft", is_published=False)

    response = api_client.get(reverse("about-us"))

    assert response.status_code == 404