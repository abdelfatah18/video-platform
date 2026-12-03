from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from apps.categories.models import Category


class CategoryAPITests(APITestCase):
    def authenticate_staff(self):
        staff = get_user_model().objects.create_user(
            username="staff", password="Str0ng-Pass-9271", is_staff=True
        )
        self.client.force_authenticate(staff)

    def test_anonymous_cannot_create_category(self):
        response = self.client.post(
            "/api/v1/categories/",
            {"name": "X", "slug": "x"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_regular_user_cannot_create_category(self):
        user = get_user_model().objects.create_user(
            username="viewer", password="Str0ng-Pass-9271"
        )
        self.client.force_authenticate(user)
        response = self.client.post(
            "/api/v1/categories/",
            {"name": "X", "slug": "x"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_category_detail(self):
        Category.objects.create(name="Programming", slug="programming")
        response = self.client.get("/api/v1/categories/programming/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Programming")

    def test_get_categories(self):
        Category.objects.create(
            name="Programming",
            slug="programming",
        )

        Category.objects.create(
            name="Technology",
            slug="technology",
        )

        response = self.client.get("/api/v1/categories/")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 2)

    def test_inactive_categories_are_not_public(self):
        Category.objects.create(
            name="Programming",
            slug="programming",
            is_active=True,
        )

        Category.objects.create(
            name="Hidden",
            slug="hidden",
            is_active=False,
        )

        response = self.client.get("/api/v1/categories/")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["slug"],
            "programming",
        )

    def test_create_category(self):
        self.authenticate_staff()
        response = self.client.post(
            "/api/v1/categories/",
            {
                "name": "Tutorials",
                "slug": "tutorials",
                "description": "Tutorial videos.",
                "is_active": True,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(
            response.data["name"],
            "Tutorials",
        )

        self.assertTrue(
            Category.objects.filter(
                slug="tutorials"
            ).exists()
        )