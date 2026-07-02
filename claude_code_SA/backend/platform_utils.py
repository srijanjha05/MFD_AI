from urllib.parse import urlparse

PLATFORM_DOMAINS = {
    "linkedin.com": "LinkedIn",
    "twitter.com": "Twitter/X",
    "x.com": "Twitter/X",
    "facebook.com": "Facebook",
    "instagram.com": "Instagram",
    "youtube.com": "YouTube",
    "youtu.be": "YouTube",
    "reddit.com": "Reddit",
    "quora.com": "Quora",
    "medium.com": "Medium",
    "valuepickr.com": "Forum",
}


def detect_platform(url: str, source: str = "") -> str:
    """
    Buckets a mention into a platform for filtering: social platforms
    by domain, otherwise "News" (NewsAPI) or "Web" (Serper/Google search).
    """
    try:
        netloc = urlparse(url).netloc.lower().replace("www.", "")
    except Exception:
        netloc = ""

    for domain, label in PLATFORM_DOMAINS.items():
        if netloc == domain or netloc.endswith("." + domain):
            return label

    return "News" if source == "newsapi" else "Web"
