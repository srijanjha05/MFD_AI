from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE = "https://forum.valuepickr.com"


def parse_valuepickr_html_results(html: str, entity_name: str) -> list[dict]:
    """
    Parses Selenium-rendered ValuePickr forum search results.
    """
    if not html:
        return []

    soup = BeautifulSoup(html, "lxml")
    results = []
    seen_urls = set()

    topic_links = soup.find_all(
        "a", class_=lambda c: c and "topic-title" in c
    )

    if not topic_links:
        topic_links = [
            a for a in soup.find_all("a", href=True)
            if entity_name.lower() in a.get_text(strip=True).lower()
        ]

    for link in topic_links:
        title = link.get_text(strip=True)
        href = link.get("href", "")

        if not title or not href or href in seen_urls:
            continue
        if entity_name.lower() not in title.lower():
            continue

        full_url = urljoin(BASE, href) if href.startswith("/") else href

        parent = link.find_parent(["div", "li", "article"])
        snippet = ""
        if parent:
            excerpt = parent.find(
                "div", class_=lambda c: c and "excerpt" in c.lower()
            )
            if excerpt:
                snippet = excerpt.get_text(strip=True)

        raw_text = f"{title}. {snippet}".strip() if snippet else title
        if len(raw_text.split()) < 5:
            continue

        seen_urls.add(href)
        results.append({
            "source_url": full_url,
            "title": title,
            "raw_text": raw_text[:500],
            "publication_name": "forum.valuepickr.com",
            "scrape_method": "valuepickr",
            "scraped_from": "forum.valuepickr.com",
        })

    print(f"[ValuePickr HTML Parser] {entity_name}: extracted {len(results)} results")
    return results
