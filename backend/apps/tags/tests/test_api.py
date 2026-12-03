from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from apps.tags.models import Tag


class TagAPITests(APITestCase):
    def setUp(self):
        staff = get_user_model().objects.create_user(
            username="staff", password="Str0ng-Pass-9271", is_staff=True
        )
        self.client.force_authenticate(staff)

    def test_anonymous_cannot_create_tag(self):
        self.client.force_authenticate(None)
        response = self.client.post(
            "/api/v1/tags/", {"name": "X", "slug": "x"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_tag(self):
        response = self.client.post(
            "/api/v1/tags/",
            {
                "name": "Django",
                "slug": "django",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(
            response.data["name"],
            "Django",
        )

        self.assertEqual(
            response.data["slug"],
            "django",
        )

        self.assertTrue(
            Tag.objects.filter(
                name="Django",
                slug="django",
            ).exists()
        )

    def test_get_tags(self):
        Tag.objects.create(
            name="Python",
            slug="python",
        )

        Tag.objects.create(
            name="React",
            slug="react",
        )

        response = self.client.get(
            "/api/v1/tags/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            len(response.data),
            2,
        )

    def test_create_tag_with_blank_name(self):
        response = self.client.post(
            "/api/v1/tags/",
            {
                "name": "   ",
                "slug": "django",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_duplicate_tag_name_is_rejected(self):
        Tag.objects.create(
            name="Django",
            slug="django",
        )

        response = self.client.post(
            "/api/v1/tags/",
            {
                "name": "Django",
                "slug": "django-2",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_duplicate_tag_slug_is_rejected(self):
        Tag.objects.create(
            name="Django",
            slug="django",
        )

        response = self.client.post(
            "/api/v1/tags/",
            {
                "name": "Django Framework",
                "slug": "django",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )