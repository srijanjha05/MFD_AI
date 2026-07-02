import json

BASE = "https://forum.valuepickr.com"


def parse_valuepickr_results(raw_json: str, entity_name: str) -> list[dict]:
    """
    ValuePickr's own search page is a JS-rendered Discourse app — the raw
    HTML has no content. Discourse exposes a public, unauthenticated JSON
    search API instead (search.json), which is what fetcher.fetch() is
    pointed at for this source. We parse that JSON directly.
    """
    if not raw_json:
        return []

    try:
        data = json.loads(raw_json)
    except Exception:
        return []

    topics_by_id = {t["id"]: t for t in data.get("topics", [])}
    results = []

    for post in data.get("posts", []):
        try:
            blurb = post.get("blurb", "") or ""
            if not blurb or entity_name.lower() not in blurb.lower():
                continue
            if len(blurb.split()) < 6:
                continue

            topic = topics_by_id.get(post.get("topic_id"))
            slug = topic["slug"] if topic else "-"
            topic_id = post.get("topic_id")
            post_number = post.get("post_number", 1)
            url = f"{BASE}/t/{slug}/{topic_id}/{post_number}"

            title = topic["title"] if topic else ""
            raw_text = f"{title}. {blurb}".strip(". ").strip()

            results.append({
                "source_url": url,
                "title": title,
                "raw_text": raw_text,
                "publication_name": "forum.valuepickr.com",
            })
        except Exception:
            continue

    print(f"[ValuePickr Parser] {entity_name}: extracted {len(results)} results")
    return results
