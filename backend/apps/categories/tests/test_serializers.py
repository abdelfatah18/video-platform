from django.test import TestCase

from apps.categories.serializers import CategorySerializer


class CategorySerializerTests(TestCase):
    def test_valid_category_data(self):
        serializer = CategorySerializer(
            data={
                "name": "Programming",
                "slug": "programming",
                "description": "Programming videos.",
                "is_active": True,
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_blank_name_is_rejected(self):
        serializer = CategorySerializer(
            data={
                "name": "   ",
                "slug": "programming",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("name", serializer.errors)