from django.db import models


class Tag(models.Model):
    name = models.CharField(
        max_length=100,
        unique=True,
    )

    slug = models.SlugField(
        max_length=120,
        unique=True,
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name