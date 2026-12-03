from django.test import TestCase

from apps.tags.models import Tag


class TagModelTests(TestCase):
    def test_tag_creation(self):
        tag = Tag.objects.create(
            name="Django",
            slug="django",
        )

        self.assertEqual(tag.name, "Django")
        self.assertEqual(tag.slug, "django")

    def test_tag_string_representation(self):
        tag = Tag.objects.create(
            name="Python",
            slug="python",
        )

        self.assertEqual(str(tag), "Python")

    def test_tag_name_is_unique(self):
        Tag.objects.create(
            name="React",
            slug="react",
        )

        with self.assertRaises(Exception):
            Tag.objects.create(
                name="React",
                slug="react-2",
            )

    def test_tag_slug_is_unique(self):
        Tag.objects.create(
            name="JavaScript",
            slug="javascript",
        )

        with self.assertRaises(Exception):
            Tag.objects.create(
                name="JS",
                slug="javascript",
            )