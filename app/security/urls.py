from urllib.parse import urlsplit

from app.settings import settings


def validate_image_url(url: str) -> str:
    """Aceita só https e só os domínios da lista ALLOWED_IMAGE_HOSTS (proteção contra SSRF)."""
    parts = urlsplit(url)

    if parts.scheme != "https":
        raise ValueError("A URL da imagem precisa usar https.")

    if parts.username or parts.password:
        raise ValueError("A URL da imagem não pode ter usuário ou senha.")

    try:
        port = parts.port
    except ValueError:
        raise ValueError("A URL da imagem tem uma porta inválida.")
    if port not in (None, 443):
        raise ValueError("A URL da imagem não pode usar outra porta.")

    if parts.hostname not in settings.ALLOWED_IMAGE_HOSTS:
        raise ValueError("Domínio da imagem não permitido.")

    return url
