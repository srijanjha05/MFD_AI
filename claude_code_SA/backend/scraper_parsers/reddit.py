from bs4 import BeautifulSoup


def parse_reddit_results(html: str, entity_name: str) -> list[dict]:
    """
    Parses old.reddit.com search result HTML — server-rendered, no JS
    required, reliably parseable with BeautifulSoup.
    """
    if not html:
        return []

    results = []
    soup = BeautifulSoup(html, "lxml")

    listings = soup.find_all("div", class_="search-result")
    if not listings:
        listings = soup.find_all("div", attrs={"data-type": "link"})

    for listing in listings:
        try:
            title_tag = (listing.find("a", class_="search-title") or
                         listing.find("a", class_="title"))
            title = title_tag.get_text(strip=True) if title_tag else ""
            post_url = title_tag.get("href", "") if title_tag else ""
            if post_url.startswith("/r/"):
                post_url = f"https://old.reddit.com{post_url}"

            snippet_tag = listing.find("div", class_="search-result-body")
            snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""

            sub_tag = listing.find("a", class_="search-subreddit-link")
            subreddit = sub_tag.get_text(strip=True) if sub_tag else "reddit"

            raw_text = f"{title}. {snippet}".strip()

            if not raw_text or entity_name.lower() not in raw_text.lower():
                continue
            if len(raw_text.split()) < 6:
                continue

            results.append({
                "source_url": post_url or f"https://old.reddit.com/search-no-link-{len(results)}",
                "title": title,
                "raw_text": raw_text,
                "publication_name": f"reddit.com/{subreddit}",
            })
        except Exception:
            continue

    print(f"[Reddit Parser] {entity_name}: extracted {len(results)} results")
    return results
