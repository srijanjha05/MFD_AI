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


def is_first_party(source_url: str, entity_name: str, raw_text: str = None) -> bool:
    """
    True if the mention is published by the company itself — its own
    website, its own official account/listing on a social platform, or its
    own app-store listing page — rather than independent/third-party
    coverage. raw_text is optional: when supplied, it also catches known
    brand-voice campaign copy (e.g. "Welcome to <Company>...") that shows up
    verbatim across multiple social posts with no captured author handle,
    where the URL alone gives no first-party signal.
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
        if any(handle in url_lower for handle in own_handles):
            return True

    # App-store / app-marketplace listing pages (own package ID or app-store
    # ID in the URL) are the company's own self-written description — first
    # party — across ANY app marketplace, not just Play Store/App Store
    # (e.g. regional stores like Indus App Store). Individual user reviews
    # are excluded from this: Google Play review permalinks carry a
    # "#review-..." fragment, and those are genuine third-party feedback
    # that should NOT be filtered out just because they're hosted on the
    # app's own listing page.
    app_ids = cfg.get("app_ids", {})
    all_app_ids = (app_ids.get("play_store") or []) + (app_ids.get("app_store") or [])
    if any(aid and aid in source_url for aid in all_app_ids) and "#review-" not in source_url:
        return True

    if raw_text:
        text_lower = raw_text.lower()
        candidates = [entity_name] + cfg.get("aliases", [])
        if any(f"welcome to {c.lower()}" in text_lower for c in candidates):
            return True

    return False
