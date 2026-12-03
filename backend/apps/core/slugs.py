from django.utils.text import slugify


def unique_slugify(instance, value, slug_field_name="slug"):
    """Return a slug for `value` that is unique for the instance's model.

    Unicode slugs are allowed so Arabic titles keep readable URLs.
    """
    model = instance.__class__
    max_length = model._meta.get_field(slug_field_name).max_length
    base = slugify(value or "", allow_unicode=True)[:max_length]
    base = base or model._meta.model_name

    queryset = model._default_manager.all()
    if instance.pk:
        queryset = queryset.exclude(pk=instance.pk)

    slug = base
    counter = 2
    while queryset.filter(**{slug_field_name: slug}).exists():
        suffix = f"-{counter}"
        slug = f"{base[: max_length - len(suffix)]}{suffix}"
        counter += 1
    return slug
