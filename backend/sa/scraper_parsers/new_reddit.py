from bs4 import BeautifulSoup


def parse_new_reddit_results(html: str, entity_name: str) -> list[dict]:
    """
    Parses new Reddit search results rendered by Selenium.
    """
    if not html:
        return []

    soup = BeautifulSoup(html, "lxml")
    results = []
    seen_urls = set()

    post_links = soup.find_all(
        "a",
        href=lambda h: h and "/r/" in h and "/comments/" in h,
    )

    for link in post_links:
        title = link.get_text(strip=True)
        href = link.get("href", "")

        if not title or href in seen_urls:
            continue
        if entity_name.lower() not in title.lower():
            continue
        if len(title.split()) < 3:
            continue

        full_url = (
            f"https://www.reddit.com{href}"
            if href.startswith("/") else href
        )

        parent = link.find_parent(["article", "div", "li"])
        snippet = ""
        if parent:
            preview = parent.find("div", attrs={"data-click-id": "text"})
            if preview:
                snippet = preview.get_text(strip=True)

        raw_text = f"{title}. {snippet}".strip() if snippet else title
        seen_urls.add(href)

        results.append({
            "source_url": full_url,
            "title": title,
            "raw_text": raw_text[:500],
            "publication_name": "reddit.com",
            "scrape_method": "new_reddit",
            "scraped_from": "reddit.com",
        })

    print(f"[New Reddit Parser] {entity_name}: extracted {len(results)} results")
    return results
