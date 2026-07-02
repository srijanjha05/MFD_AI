from bs4 import BeautifulSoup
from urllib.parse import parse_qs, urlparse


def _clean_google_url(href: str) -> str:
    if href.startswith("/url?"):
        parsed = urlparse(href)
        return (parse_qs(parsed.query).get("q") or [""])[0]
    return href


def parse_google_results(html: str, entity_name: str) -> list[dict]:
    if not html:
        return []

    soup = BeautifulSoup(html, "lxml")
    results = []
    seen = set()

    for block in soup.select("div.g, div[data-sokoban-container], div.MjjYud"):
        link = block.find("a", href=True)
        heading = block.find(["h3"])
        if not link or not heading:
            continue

        title = heading.get_text(" ", strip=True)
        href = _clean_google_url(link.get("href", ""))
        if not title or not href or href in seen:
            continue

        snippet_tag = block.find("div", class_=lambda c: c and "VwiC3b" in c)
        snippet = snippet_tag.get_text(" ", strip=True) if snippet_tag else ""
        raw_text = f"{title}. {snippet}".strip()
        if entity_name.lower() not in raw_text.lower():
            continue
        if len(raw_text.split()) < 5:
            continue

        seen.add(href)
        host = urlparse(href).netloc or "google"
        results.append({
            "source_url": href,
            "title": title,
            "raw_text": raw_text[:700],
            "publication_name": host,
            "scrape_method": "google",
        })

    print(f"[Google Parser] {entity_name}: extracted {len(results)} results")
    return results
