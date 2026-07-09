"""
/api/news endpoints

GET /api/news/feed     — latest news items per entity (sc_sentiment_records where source='news')
GET /api/news/digest   — per-entity AI article (150-200 words), latest_date, and source list
"""
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor

import requests
from fastapi import APIRouter, Query

router = APIRouter()

GROQ_URL   = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.1-8b-instant"


# ------------------------------------------------------------------ #
#  Feed                                                               #
# ------------------------------------------------------------------ #

@router.get("/feed")
def news_feed(
    entity: str = Query(None),
    limit:  int = Query(30, le=100),
):
    from backend.sa.db.client import get_supabase
    sb = get_supabase()

    q = (sb.table("sc_sentiment_records")
         .select("*")
         .eq("source", "news")
         .order("classified_at", desc=True))
    if entity:
        q = q.eq("entity", entity)
    res = q.limit(limit).execute()
    records = res.data or []

    raw_ids = [r["raw_mention_id"] for r in records if r.get("raw_mention_id")]
    raw_by_id = {}
    if raw_ids:
        raw_res = (sb.table("sc_raw_mentions")
                   .select("id,source_url,collected_at,published_at")
                   .in_("id", raw_ids)
                   .execute())
        raw_by_id = {r["id"]: r for r in (raw_res.data or [])}

    for r in records:
        raw = raw_by_id.get(r.get("raw_mention_id"), {})
        r["source_url"]  = raw.get("source_url")
        r["collected_at"] = raw.get("collected_at")
        if not r.get("published_at"):
            r["published_at"] = raw.get("published_at")

    return {"items": records, "count": len(records)}


# ------------------------------------------------------------------ #
#  Digest                                                             #
# ------------------------------------------------------------------ #

UTILITY_TITLES = {
    "pay online", "integrations", "disclaimer", "knowledge base", "forums",
    "forum", "blog", "home", "login", "sign up", "register", "privacy policy",
    "terms", "sitemap", "faq", "support", "pricing", "careers", "about us",
    "about", "contact us", "contact", "help", "documentation", "docs",
    "newsletter", "subscribe", "unsubscribe", "terms of service", "news",
    "resources", "downloads", "gallery", "tax calculator", "income tax calculator",
    "latest nav", "integration partners", "latest mutual fund dividends",
}

# Substrings that mark a title as noise (checked case-insensitively)
NOISE_FRAGMENTS = [
    "cams brokage file", "cams(folio master file)", "[pdf]",
    "app store - apple", "apps on google play",
    "aplikacije na google playu", "aplicaciones de google play",
    "aplicativos google play",
]


NOISE_URL_PATHS = (
    "/contact", "/about", "/invoice", "/utilities",
    "/privacy-policy", "/integration-partner",
    "adventuretrip", "waterpark",  # wrong/unrelated pages
)


def _is_noise(title: str, url: str) -> bool:
    t = title.lower().strip()
    if len(t) < 8:
        return True

    # Strip common " - Company Name" and " | Subtitle" suffixes, check each segment
    segments = [s.strip() for s in t.replace(" | ", " - ").split(" - ")]
    if any(seg in UTILITY_TITLES for seg in segments):
        return True

    if any(f in t for f in NOISE_FRAGMENTS):
        return True

    # App Store / Play Store listing pages in any language
    u = (url or "").lower()
    if ("apps.apple.com" in u or "play.google.com" in u) and "/app/" in u:
        return True

    # URL path patterns that are never news content
    try:
        from urllib.parse import urlparse
        path = urlparse(u).path.lower()
        if any(p in path for p in NOISE_URL_PATHS):
            return True
    except Exception:
        pass

    # Job postings
    job_words = ("growth marketer", "we're hiring", "we are hiring", "job opening",
                 " hiring ", "open position", "job node", " engineer at ", " manager at ")
    if any(w in t for w in job_words):
        return True

    # Pricing pages
    if "pricing" in segments[0] or "aum-based plans" in t:
        return True

    # Posts where first 3+ tokens are all hashtags
    words = t.split()
    leading_hashtags = sum(1 for w in words[:4] if w.startswith("#"))
    if leading_hashtags >= 3:
        return True

    return False


def _url_is_dead(url: str, timeout: float = 4.0) -> bool:
    """True only on a confirmed 404/410 — company sites restructure their
    URLs over time, so an old collected link can go dead even though it was
    valid at collection time. Anything inconclusive (timeout, connection
    error, 403/405 from bot-blocking, 5xx) is treated as "keep it" rather
    than penalizing a possibly-live site we just couldn't verify."""
    try:
        r = requests.head(url, timeout=timeout, allow_redirects=True)
        return r.status_code in (404, 410)
    except Exception:
        return False


def _filter_dead_links(items: list[dict]) -> list[dict]:
    """Drops candidate source items whose URL returns a confirmed 404/410 so
    What's New never hyperlinks a page that no longer exists."""
    urls = [item.get("source_url") for item in items]

    def check(url):
        return _url_is_dead(url) if url else False

    with ThreadPoolExecutor(max_workers=8) as pool:
        dead_flags = list(pool.map(check, urls))

    return [item for item, dead in zip(items, dead_flags) if not dead]


def _build_digests(entity: str = None, days: int = 7) -> dict:
    """
    Core digest logic — callable directly from other modules (e.g. email router)
    without FastAPI's Query wrapper interfering. `days` widens the freshness
    window beyond the default 7 — an explicit opt-in (see /digest's `days`
    query param) for when you want first-party content included even though
    its original publish date is older than a week; the default stays 7 for
    every normal load.
    """
    from backend.sa.db.client import get_supabase
    from backend.sa.entities import ENTITY_NAMES
    from backend.sa.first_party import is_first_party
    sb = get_supabase()

    from datetime import datetime, timedelta, timezone
    from dateutil import parser as dateparser
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)
    cutoff_iso = cutoff.isoformat()

    target_entities = [entity] if entity else ENTITY_NAMES
    digests = []

    for ent in target_entities:
        # Fetch records classified in the last 7 days (broad net for efficiency)
        res = (sb.table("sc_sentiment_records")
               .select("id,source,title,raw_text,classified_at,published_at,publication_name,raw_mention_id")
               .eq("entity", ent)
               .gte("classified_at", cutoff_iso)
               .order("classified_at", desc=True)
               .limit(60)
               .execute())
        all_records = res.data or []

        # Fetch source_url + published_at from sc_raw_mentions
        raw_ids = [i["raw_mention_id"] for i in all_records if i.get("raw_mention_id")]
        raw_by_id = {}
        if raw_ids:
            for i in range(0, len(raw_ids), 100):
                batch = raw_ids[i:i+100]
                raw_res = (sb.table("sc_raw_mentions")
                           .select("id,source_url,published_at")
                           .in_("id", batch)
                           .execute())
                raw_by_id.update({r["id"]: r for r in (raw_res.data or [])})

        for item in all_records:
            raw = raw_by_id.get(item.get("raw_mention_id"), {})
            item["source_url"] = raw.get("source_url")
            if not item.get("published_at"):
                item["published_at"] = raw.get("published_at")

        # Build the "recent" pool using two-tier date logic:
        # Tier 1 — has published_at: must be within the 7-day window (strict)
        # Tier 2 — no published_at: allowed only if (a) src=news/rss (news APIs return
        #          fresh articles) OR (b) first-party serper (own site, always relevant).
        #          The outer classified_at >= cutoff_iso DB filter already ensures these
        #          were collected in the most recent run.
        recent_items = []
        seen_title_keys: set = set()
        for item in all_records:
            src = item.get("source", "")
            title = (item.get("title") or "").strip()
            url = item.get("source_url") or ""

            if _is_noise(title, url):
                continue

            pub_str = item.get("published_at")
            if pub_str:
                # Has a date — must be within the 7-day window
                try:
                    pub_dt = dateparser.parse(pub_str)
                    if pub_dt.tzinfo is None:
                        pub_dt = pub_dt.replace(tzinfo=timezone.utc)
                    if pub_dt < cutoff:
                        continue  # old content — skip
                except Exception:
                    continue  # unparseable date — skip
            else:
                # No date — only allow news/rss (fresh by nature) or first-party serper
                fp = is_first_party(url, ent)
                if src not in ("news", "rss") and not (src == "serper" and fp):
                    continue

            # Dedup near-identical titles
            title_key = title.lower()[:40]
            if title_key in seen_title_keys:
                continue
            seen_title_keys.add(title_key)

            if src in ("news", "rss") or (src == "serper" and is_first_party(url, ent)):
                recent_items.append(item)

            if len(recent_items) >= 20:
                break

        items = _filter_dead_links(recent_items)
        no_recent = len(items) == 0

        if no_recent:
            digests.append({
                "entity":        ent,
                "article":       f"No new developments found for {ent}.",
                "latest_date":   None,
                "sources":       [],
                "sources_count": 0,
                "no_recent":     True,
                "days":          days,
            })
            continue

        if len(digests) > 0:
            time.sleep(3)  # avoid Groq rate limit between entities
        article   = _generate_article(ent, items)
        latest_dt = _latest_date(items)

        digests.append({
            "entity":        ent,
            "article":       article,
            "latest_date":   latest_dt,
            "sources":       [],          # inline links replace the chips
            "sources_count": len(items),
            "no_recent":     False,
            "days":          days,
        })

    return {"digests": digests}


@router.get("/digest")
def news_digest(entity: str = Query(None), days: int = Query(7, ge=1, le=365)):
    """
    Returns a per-entity AI article (~150-200 words), the most recent
    publish date found among the source items, and a list of source links.
    `days` is an explicit opt-in override (default 7) for widening the
    freshness window — e.g. to surface older first-party content when
    nothing genuinely new exists yet.
    """
    return _build_digests(entity, days=days)


# ------------------------------------------------------------------ #
#  Helpers                                                            #
# ------------------------------------------------------------------ #

def _generate_article(entity: str, items: list[dict]) -> str:
    """Calls Groq to write a brief with inline HTML hyperlinks. Falls back to plain text."""
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        return _fallback_article(entity, items)

    snippets = []
    for i, item in enumerate(items[:15], 1):
        text = (item.get("raw_text") or item.get("title") or "")[:300]
        title = item.get("title") or ""
        url = item.get("source_url") or ""
        pub = (item.get("published_at") or "")[:10]
        entry = f"[{i}] title: {title}\n    url: {url}\n    date: {pub}\n    content: {text}"
        snippets.append(entry)

    prompt = f"""You are writing a competitive intelligence brief for internal use.

SUBJECT: Latest developments for {entity}

STRICT RULES:
1. DO NOT introduce the company ("X is an Indian platform...") — jump straight to the news
2. Only mention things explicitly in the sources below — no inventing or padding
3. Cover: product launches, new features, partnerships, awards, funding, notable events
4. Skip generic marketing fluff ("empowering advisors", "growing presence")
5. Do NOT reference the time window at all — no "last 7 days", "this week", "recently", "over the
   past week", etc. Just state what happened, e.g. "X launched Y" not "Over the last 7 days, X launched Y"
6. 2-3 short paragraphs, plain prose, no bullet points, no markdown
7. Do NOT repeat this "SUBJECT:" line or any other part of these instructions in your output — start
   directly with the first sentence of the brief
8. INLINE HYPERLINKS: when you mention a specific fact/product/event from a source, hyperlink the key term using HTML like: <a href="SOURCE_URL" style="color:#2563eb;text-decoration:underline;">key term</a>
   — use the exact URL from that source
   — hyperlink the specific word or short phrase, not a whole sentence
9. Stop when the news runs out — do not add filler

SOURCES:
{chr(10).join(snippets)}

Write 100-160 words of HTML-formatted prose with inline hyperlinks."""

    try:
        r = requests.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={
                "model":       GROQ_MODEL,
                "messages":    [{"role": "user", "content": prompt}],
                "temperature": 0.3,
                "max_tokens":  500,
            },
            timeout=25,
        )
        r.raise_for_status()
        return _clean_article(r.json()["choices"][0]["message"]["content"])
    except Exception as e:
        print(f"[NewsDigest] Groq error for {entity}: {e}")
        return _fallback_article(entity, items)


_TIME_WINDOW_PHRASES = re.compile(
    r"\b(over the (last|past) (seven|7) days|in the (last|past) (seven|7) days|"
    r"over the (last|past) week|(this|in the) (past |last )?week|recently,?)\b",
    re.IGNORECASE,
)


def _clean_article(text: str) -> str:
    """Strips a leaked prompt-scaffold line (e.g. a literal "SUBJECT: ..." echo)
    and any stray reference to the collection time window that the model
    included despite being told not to — the article should read as
    dateless prose, not "over the last 7 days...". """
    lines = [l for l in text.strip().splitlines() if not l.strip().upper().startswith("SUBJECT:")]
    cleaned = "\n".join(lines).strip()
    cleaned = _TIME_WINDOW_PHRASES.sub("", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    return cleaned


def _fallback_article(entity: str, items: list[dict]) -> str:
    headlines = [i["title"] for i in items[:5] if i.get("title")]
    if not headlines:
        return f"No recent news collected for {entity}."
    return (
        f"Recent coverage for {entity} includes: "
        + "; ".join(headlines[:3])
        + "."
    )


def _latest_date(items: list[dict]) -> str | None:
    dates = []
    for item in items:
        d = item.get("published_at") or item.get("classified_at")
        if d:
            dates.append(d)
    if not dates:
        return None
    # Return the lexicographically largest ISO date string (newest)
    return max(dates)


def _build_sources(items: list[dict]) -> list[dict]:
    seen_urls: set[str] = set()
    sources = []
    for item in items[:10]:
        url = item.get("source_url")
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        sources.append({
            "title":       item.get("title") or "",
            "url":         url,
            "publication": item.get("publication_name") or "",
            "date":        item.get("published_at") or item.get("classified_at"),
        })
    return sources
