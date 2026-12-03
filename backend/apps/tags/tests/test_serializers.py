from django.test import TestCase

from apps.tags.serializers import TagSerializer


class TagSerializerTests(TestCase):
    def test_valid_tag_data(self):
        serializer = TagSerializer(
            data={
                "name": "Django",
                "slug": "django",
            }
        )

        self.assertTrue(serializer.is_valid())
        self.assertEqual(
            serializer.validated_data["name"],
            "Django",
        )
        self.assertEqual(
            serializer.validated_data["slug"],
            "django",
        )

    def test_name_is_trimmed(self):
        serializer = TagSerializer(
            data={
                "name": "  Django  ",
                "slug": "django",
            }
        )

        self.assertTrue(serializer.is_valid())
        self.assertEqual(
            serializer.validated_data["name"],
            "Django",
        )

    def test_blank_name_is_rejected(self):
        serializer = TagSerializer(
            data={
                "name": "   ",
                "slug": "django",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("name", serializer.errors)

    def test_blank_slug_is_rejected(self):
        serializer = TagSerializer(
            data={
                "name": "Django",
                "slug": "   ",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("slug", serializer.errors)