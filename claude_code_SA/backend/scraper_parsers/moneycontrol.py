from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE = "https://www.moneycontrol.com"


def parse_moneycontrol_results(html: str, entity_name: str) -> list[dict]:
    """
    Parses MoneyControl news search results.
    """
    if not html:
        return []

    soup = BeautifulSoup(html, "lxml")
    results = []
    seen_urls = set()

    news_items = (
        soup.find_all("li", class_=lambda c: c and "clearfix" in (c or "")) or
        soup.find_all("div", class_=lambda c: c and "news_li" in (c or "")) or
        soup.find_all("article") or
        soup.find_all("div", class_=lambda c: c and "card" in (c or "").lower())
    )

    for item in news_items:
        link = item.find("a", href=True)
        if not link:
            continue

        title = link.get_text(strip=True)
        href = link.get("href", "")

        if not title or href in seen_urls:
            continue
        if entity_name.lower() not in title.lower():
            continue

        full_url = urljoin(BASE, href) if href.startswith("/") else href

        desc_tag = item.find("p") or item.find(
            "div", class_=lambda c: c and "desc" in (c or "").lower()
        )
        desc = desc_tag.get_text(strip=True) if desc_tag else ""

        raw_text = f"{title}. {desc}".strip() if desc else title
        if len(raw_text.split()) < 5:
            continue

        seen_urls.add(href)
        results.append({
            "source_url": full_url,
            "title": title,
            "raw_text": raw_text[:500],
            "publication_name": "moneycontrol.com",
            "scrape_method": "moneycontrol",
            "scraped_from": "moneycontrol.com",
        })

    print(f"[MoneyControl Parser] {entity_name}: extracted {len(results)} results")
    return results
