from bs4 import BeautifulSoup


def parse_quora_results(html: str, entity_name: str) -> list[dict]:
    """
    Parses Quora search result HTML. Quora serves partial content without
    login but aggressively blocks automated access — empty results here
    just mean Quora returned a login wall for this request, which is
    expected and non-fatal.
    """
    if not html:
        return []

    results = []
    soup = BeautifulSoup(html, "lxml")

    question_links = soup.find_all(
        "a",
        href=lambda h: bool(h) and any(
            tok in h for tok in ("/Is-", "/What-", "/How-", "/Does-", "/Why-", "/Are-")
        )
    )

    seen = set()
    for link in question_links:
        try:
            href = link.get("href", "")
            if not href or href in seen:
                continue

            title = link.get_text(strip=True)
            if not title or entity_name.lower() not in title.lower():
                continue

            full_url = f"https://www.quora.com{href}" if href.startswith("/") else href
            seen.add(href)

            parent = link.parent
            snippet = ""
            if parent:
                sibling_text = parent.get_text(strip=True)
                if len(sibling_text) > len(title):
                    snippet = sibling_text[len(title):200].strip()

            raw_text = f"{title}. {snippet}".strip() if snippet else title
            if len(raw_text.split()) < 5:
                continue

            results.append({
                "source_url": full_url,
                "title": title,
                "raw_text": raw_text,
                "publication_name": "quora.com",
            })
        except Exception:
            continue

    print(f"[Quora Parser] {entity_name}: extracted {len(results)} results")
    return results
