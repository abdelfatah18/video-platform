from django.test import TestCase

from apps.categories.models import Category


class CategoryModelTests(TestCase):
    def test_category_creation(self):
        category = Category.objects.create(
            name="Programming",
            slug="programming",
            description="Programming videos.",
        )

        self.assertEqual(category.name, "Programming")
        self.assertEqual(category.slug, "programming")
        self.assertTrue(category.is_active)

    def test_category_string_representation(self):
        category = Category.objects.create(
            name="Technology",
            slug="technology",
        )

        self.assertEqual(str(category), "Technology")