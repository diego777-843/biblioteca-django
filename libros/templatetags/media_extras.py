from django import template
from django.core.files.storage import default_storage

register = template.Library()


@register.filter
def media_url(value):
    """Devuelve la URL del almacenamiento (local o bucket) para una ruta relativa."""
    if not value:
        return ''
    return default_storage.url(value)


@register.filter
def portada_url(value):
    """Las portadas guardan solo el nombre del archivo; viven en 'portadas/'."""
    if not value:
        return ''
    return default_storage.url(f'portadas/{value}')
