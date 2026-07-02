"""
WebsiteCollector — scrapes each company's own blog/news pages.

Fetches the listing page, extracts article links (same domain),
then uses Trafilatura to pull the full article text.
Captures first-party announcements that Serper organic search misses
(e.g. a new product page or blog post that hasn't been indexed yet).
"""
import re
import time
import requests
from urllib.parse import urljoin, urlparse
from collections import defaultdict
from backend.sa.platform_utils import detect_platform

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; MFD-Intelligence-Bot/1.0)"}
MAX_ARTICLES_PER_URL = 10   # most recent articles per listing page
MIN_CONTENT_WORDS     = 40


class WebsiteCollector:

    def __init__(self):
        self.stats = defaultdict(lambda: {
            "listing_pages": 0, "articles_found": 0,
            "fetched": 0, "errors": 0,
        })

    def collect_entity(self, entity: dict) -> list[dict]:
        name      = entity["name"]
        blog_urls = entity.get("blog_urls", [])
        if not blog_urls:
            return []

        results = []
        seen: set[str] = set()

        for listing_url in blog_urls:
            self.stats[name]["listing_pages"] += 1
            try:
                article_links = self._get_article_links(listing_url)
                self.stats[name]["articles_found"] += len(article_links)

                for url, title in article_links[:MAX_ARTICLES_PER_URL]:
                    if url in seen:
                        continue
                    seen.add(url)
                    content = self._fetch_content(url)
                    if not content:
                        continue
                    results.append({
                        "entity":           name,
                        "source":           "news",
                        "source_url":       url,
                        "title":            title,
                        "raw_text":         content[:3000],
                        "publication_name": urlparse(listing_url).netloc.replace("www.", ""),
                        "published_at":     None,
                        "platform":         detect_platform(url, "news"),
                        "content_type":     "news",
                    })
                    self.stats[name]["fetched"] += 1
                    time.sleep(0.5)

            except Exception as e:
                self.stats[name]["errors"] += 1
                print(f"[Website] Error on {listing_url}: {e}")

        print(f"[Website] {name}: {len(results)} articles from {len(blog_urls)} pages")
        return results

    def collect_all(self) -> list[dict]:
        from backend.sa.entities import ENTITIES
        all_results = []
        for entity in ENTITIES:
            all_results.extend(self.collect_entity(entity))
        return all_results

    def diagnostics(self) -> dict:
        return dict(self.stats)

    # ------------------------------------------------------------------ #

    def _get_article_links(self, listing_url: str) -> list[tuple[str, str]]:
        """
        Fetches the blog listing page and extracts (url, title) pairs
        for articles on the same domain.
        """
        base_domain = urlparse(listing_url).netloc

        r = requests.get(listing_url, headers=HEADERS, timeout=15, verify=False)
        r.raise_for_status()
        html = r.text

        # Extract all <a href="...">...</a> pairs
        pattern = re.compile(
            r'<a[^>]+href=["\']([^"\'#?][^"\']*)["\'][^>]*>(.*?)</a>',
            re.IGNORECASE | re.DOTALL,
        )
        links = []
        seen_urls: set[str] = set()

        for match in pattern.finditer(html):
            href  = match.group(1).strip()
            inner = re.sub(r'<[^>]+>', '', match.group(2)).strip()
            title = inner[:200] if inner else ""

            # Resolve relative URLs
            full_url = urljoin(listing_url, href)
            parsed   = urlparse(full_url)

            # Must be same domain, http(s), not the listing page itself
            if parsed.netloc != base_domain:
                continue
            if parsed.scheme not in ("http", "https"):
                continue
            if full_url.rstrip("/") == listing_url.rstrip("/"):
                continue
            if full_url in seen_urls:
                continue
            # Normalise whitespace in title
            title = " ".join(title.split())
            if len(title) < 5:
                continue

            # Skip obvious non-article paths
            path = parsed.path.lower()
            if any(skip in path for skip in (
                "/category/", "/tag/", "/author/", "/page/",
                "/wp-content/", "/cdn-cgi/", "/assets/",
                ".jpg", ".png", ".css", ".js", ".pdf",
            )):
                continue

            # Skip utility / non-content pages
            skip_titles = {
                "about", "about us", "contact", "contact us", "careers",
                "privacy policy", "terms", "sitemap", "home", "login",
                "sign up", "register", "faq", "support", "pricing",
                "disclaimer", "pay online", "integrations", "knowledge base",
                "forums", "forum", "help", "documentation", "docs",
                "newsletter", "subscribe", "unsubscribe", "terms of service",
                "blog", "news", "resources", "downloads", "gallery",
            }
            if title.lower() in skip_titles:
                continue

            seen_urls.add(full_url)
            links.append((full_url, title))

        return links

    def _fetch_content(self, url: str) -> str | None:
        """Fetches and extracts article text via Trafilatura."""
        try:
            import trafilatura
            downloaded = trafilatura.fetch_url(url, no_ssl=True)
            if not downloaded:
                return None
            text = trafilatura.extract(
                downloaded,
                include_comments=False,
                include_tables=False,
                no_fallback=False,
            )
            if not text or len(text.split()) < MIN_CONTENT_WORDS:
                return None
            return text
        except Exception:
            return None
