from urllib.parse import urlparse
from backend.sa.entities import ENTITIES

ENTITY_CONFIG = {e["name"]: e for e in ENTITIES}

# Domains where a matching handle in the URL means "this is the company's
# own account/listing", not independent third-party coverage.
OWNED_PLATFORM_DOMAINS = [
    "linkedin.com", "facebook.com", "instagram.com",
    "twitter.com", "x.com", "youtube.com",
    "apps.apple.com", "play.google.com",
]


def is_first_party(source_url: str, entity_name: str) -> bool:
    """
    True if the mention is published by the company itself — its own
    website, or its own official account/listing on a social platform or
    app store — rather than independent/third-party coverage.
    """
    if not source_url:
        return False

    cfg = ENTITY_CONFIG.get(entity_name)
    if not cfg:
        return False

    try:
        netloc = urlparse(source_url).netloc.lower().replace("www.", "")
    except Exception:
        return False

    own_domains = cfg.get("own_domains", [])
    if any(netloc == d or netloc.endswith("." + d) for d in own_domains):
        return True

    if any(netloc == d or netloc.endswith("." + d) for d in OWNED_PLATFORM_DOMAINS):
        url_lower = source_url.lower()
        own_handles = cfg.get("own_handles", [])
        return any(handle in url_lower for handle in own_handles)

    return False
