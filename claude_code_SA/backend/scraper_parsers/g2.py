from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE = "https://www.g2.com"


def parse_g2_results(html: str, entity_name: str) -> list[dict]:
    if not html:
        return []

    soup = BeautifulSoup(html, "lxml")
    results = []
    seen = set()

    links = soup.find_all(
        "a",
        href=lambda h: h and ("/products/" in h or "/categories/" in h),
    )

    for link in links:
        title = link.get_text(" ", strip=True)
        href = link.get("href", "")
        if not title or href in seen:
            continue

        parent = link.find_parent(["div", "li", "article"])
        snippet = parent.get_text(" ", strip=True)[:500] if parent else ""
        raw_text = f"{title}. {snippet}".strip()
        if entity_name.lower() not in raw_text.lower():
            continue
        if len(raw_text.split()) < 5:
            continue

        seen.add(href)
        results.append({
            "source_url": urljoin(BASE, href),
            "title": title[:180],
            "raw_text": raw_text[:700],
            "publication_name": "g2.com",
            "scrape_method": "g2",
        })

    print(f"[G2 Parser] {entity_name}: extracted {len(results)} results")
    return results
