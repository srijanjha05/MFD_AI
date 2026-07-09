from collections import Counter

from fastapi import APIRouter, Query
from backend.sa.db.client import get_supabase
from backend.sa.entities import ENTITY_NAMES, OWN_DOMAINS
from backend.sa.first_party import is_first_party

router = APIRouter()


def _fetch_raw_by_id(supabase, raw_ids: list) -> dict:
    """Fetch sc_raw_mentions rows in batches of 100 to avoid URL length limits."""
    result = {}
    for i in range(0, len(raw_ids), 100):
        batch = raw_ids[i:i + 100]
        res = supabase.table("sc_raw_mentions") \
            .select("id,source_url,collected_at") \
            .in_("id", batch) \
            .execute()
        for r in (res.data or []):
            result[r["id"]] = r
    return result


@router.get("/overview")
def overview(platform: str = Query(None)):
    """
    Latest weekly summary for all entities.
    When platform is specified, computes live stats from sc_sentiment_records
    filtered by that platform instead of using pre-computed weekly summaries.
    """
    supabase = get_supabase()
    results = []

    for entity_name in ENTITY_NAMES:
        if platform:
            res = supabase.table("sc_sentiment_records") \
                .select("sentiment") \
                .eq("entity", entity_name) \
                .eq("platform", platform) \
                .execute()
            records = res.data or []
            if records:
                total = len(records)
                pos = sum(1 for r in records if r.get("sentiment") == "positive")
                neg = sum(1 for r in records if r.get("sentiment") == "negative")
                neu = sum(1 for r in records if r.get("sentiment") == "neutral")
                mix = sum(1 for r in records if r.get("sentiment") == "mixed")
                summary = {
                    "entity": entity_name,
                    "total_mentions": total,
                    "positive_pct": round(pos / total * 100) if total else 0,
                    "negative_pct": round(neg / total * 100) if total else 0,
                    "neutral_pct": round(neu / total * 100) if total else 0,
                    "mixed_pct": round(mix / total * 100) if total else 0,
                    "top_key_phrases": [],
                    "ai_narrative": None,
                }
                results.append({"entity": entity_name, "has_data": True, "summary": summary})
            else:
                results.append({"entity": entity_name, "has_data": False, "summary": None})
        else:
            res = supabase.table("sc_weekly_summaries") \
                .select("*") \
                .eq("entity", entity_name) \
                .order("week_start", desc=True) \
                .limit(1) \
                .execute()
            # All-time sentiment distribution across every mention ever
            # collected for this entity, not just the latest weekly
            # collection run — the badge/bar should reflect the full
            # history, while total_mentions (from the weekly summary row)
            # stays as the "this week" figure shown alongside it. The
            # narrative/top-phrase text is regenerated here too (template,
            # not another LLM call) so it doesn't keep describing just the
            # latest week while the bar above it shows all-time numbers.
            all_time_res = supabase.table("sc_sentiment_records") \
                .select("sentiment,key_phrase") \
                .eq("entity", entity_name) \
                .execute()
            all_time_records = all_time_res.data or []
            all_time_total = len(all_time_records)
            if all_time_total:
                pos = sum(1 for r in all_time_records if r.get("sentiment") == "positive")
                neg = sum(1 for r in all_time_records if r.get("sentiment") == "negative")
                neu = sum(1 for r in all_time_records if r.get("sentiment") == "neutral")
                mix = sum(1 for r in all_time_records if r.get("sentiment") == "mixed")
                all_time_pcts = {
                    "positive_pct": round(pos / all_time_total * 100),
                    "negative_pct": round(neg / all_time_total * 100),
                    "neutral_pct": round(neu / all_time_total * 100),
                    "mixed_pct": round(mix / all_time_total * 100),
                }
                phrase_counts = Counter(
                    r.get("key_phrase", "").strip()
                    for r in all_time_records if r.get("key_phrase", "").strip()
                )
                all_time_top_phrases = [
                    {"phrase": p, "count": c} for p, c in phrase_counts.most_common(5)
                ]
                all_time_narrative = (
                    f"{entity_name} has received {all_time_total} online mentions "
                    f"to date. Sentiment has been {all_time_pcts['positive_pct']}% positive "
                    f"and {all_time_pcts['negative_pct']}% negative overall."
                )
            else:
                all_time_pcts = {"positive_pct": 0, "negative_pct": 0, "neutral_pct": 0, "mixed_pct": 0}
                all_time_top_phrases = []
                all_time_narrative = None

            if res.data:
                summary = res.data[0]
                summary["all_time_total"] = all_time_total
                summary.update(all_time_pcts)
                summary["top_key_phrases"] = all_time_top_phrases
                summary["ai_narrative"] = all_time_narrative
                results.append({"entity": entity_name, "has_data": True, "summary": summary})
            else:
                results.append({"entity": entity_name, "has_data": False, "summary": None, "all_time_total": all_time_total})

    total_with_data = sum(1 for r in results if r["has_data"])
    return {
        "entities": results,
        "total_entities": len(ENTITY_NAMES),
        "entities_with_data": total_with_data,
        "filtered_by_platform": platform,
    }


@router.get("/mentions")
def mentions(
    entity: str = Query(None),
    sentiment: str = Query(None),
    source: str = Query(None),
    platform: str = Query(None),
    exclude_own_domain: bool = Query(False),
    hide_domain: str = Query(None),
    hide_first_party: bool = Query(False),
    date_from: str = Query(None),
    date_to: str = Query(None),
    date_field: str = Query("published_at"),
    limit: int = Query(20, le=1000),
    offset: int = Query(0)
):
    """
    Returns classified mentions.
    Filter by entity, sentiment, source, or platform (LinkedIn, Twitter/X,
    YouTube, News, Web, etc). exclude_own_domain hides mentions whose source
    page is on compoundexpress.com/.in itself — useful for competitor
    entities, since anything we publish about a competitor is not
    independent coverage. hide_domain is a free-text version of the same
    idea: hides any mention whose source_url contains the given substring
    (e.g. "youtube.com" hides all YouTube results, not just our own domain).
    Every mention is also tagged is_first_party: true if it's published by
    the mentioned company itself (its own site, or its own official
    LinkedIn/Facebook/Instagram/app-store listing) rather than independent
    coverage — computed per-entity, for all 6 companies, not just
    Compoundexpress. hide_first_party drops those from the results.
    If no entity specified, returns all entities.
    """
    supabase = get_supabase()
    q = supabase.table("sc_sentiment_records") \
        .select("*") \
        .order("classified_at", desc=True)

    if entity:
        q = q.eq("entity", entity)
    if sentiment:
        q = q.eq("sentiment", sentiment)
    if source:
        q = q.eq("source", source)
    if platform:
        q = q.eq("platform", platform)

    # exclude_own_domain/hide_domain require joining source_url before we
    # know which rows to drop, so pagination happens in Python for that
    # path instead of pushing range() to the DB.
    needs_url_filter = exclude_own_domain or hide_domain or hide_first_party
    if needs_url_filter:
        res = q.execute()
    else:
        res = q.range(offset, offset + limit - 1).execute()
    records = res.data or []

    raw_ids = [r["raw_mention_id"] for r in records if r.get("raw_mention_id")]
    raw_by_id = _fetch_raw_by_id(supabase, raw_ids) if raw_ids else {}

    for r in records:
        raw = raw_by_id.get(r.get("raw_mention_id"), {})
        r["source_url"] = raw.get("source_url")
        r["collected_at"] = raw.get("collected_at")
        r["is_first_party"] = is_first_party(r["source_url"], r.get("entity"))

    if date_from or date_to:
        from dateutil import parser as dateparser
        try:
            dt_from = dateparser.parse(date_from).date() if date_from else None
            dt_to   = dateparser.parse(date_to).date()   if date_to   else None
        except Exception:
            dt_from = dt_to = None
        filtered = []
        for r in records:
            date_str = r.get("collected_at") if date_field == "collected_at" else r.get("published_at")
            if not date_str:
                continue
            try:
                dt = dateparser.parse(date_str).date()
                if dt_from and dt < dt_from:
                    continue
                if dt_to and dt > dt_to:
                    continue
                filtered.append(r)
            except Exception:
                pass
        records = filtered

    if exclude_own_domain:
        records = [
            r for r in records
            if not any(d in (r.get("source_url") or "").lower() for d in OWN_DOMAINS)
        ]
    if hide_domain:
        needle = hide_domain.lower().strip()
        records = [
            r for r in records
            if needle not in (r.get("source_url") or "").lower()
        ]
    if hide_first_party:
        records = [r for r in records if not r["is_first_party"]]
    if needs_url_filter:
        records = records[offset:offset + limit]

    return {
        "mentions": records,
        "count": len(records),
        "filters": {
            "entity": entity, "sentiment": sentiment, "source": source,
            "platform": platform, "exclude_own_domain": exclude_own_domain,
            "hide_domain": hide_domain, "hide_first_party": hide_first_party
        }
    }


@router.get("/date-range")
def date_range():
    """
    Earliest and latest collected_at timestamps across all raw mentions.
    Tells the caller what date range the current dataset was sourced from.
    """
    supabase = get_supabase()

    earliest = supabase.table("sc_raw_mentions") \
        .select("collected_at") \
        .order("collected_at", desc=False) \
        .limit(1) \
        .execute()
    latest = supabase.table("sc_raw_mentions") \
        .select("collected_at") \
        .order("collected_at", desc=True) \
        .limit(1) \
        .execute()

    return {
        "earliest_collected_at": (earliest.data or [{}])[0].get("collected_at"),
        "latest_collected_at": (latest.data or [{}])[0].get("collected_at"),
    }


@router.get("/compare")
def compare():
    """
    Side-by-side comparison of all 5 entities for the current week.
    Used for the share-of-voice comparison view.
    """
    supabase = get_supabase()
    comparison = []

    for entity_name in ENTITY_NAMES:
        res = supabase.table("sc_weekly_summaries") \
            .select("entity,total_mentions,positive_pct,"
                    "negative_pct,neutral_pct,top_key_phrases") \
            .eq("entity", entity_name) \
            .order("week_start", desc=True) \
            .limit(1) \
            .execute()

        if res.data:
            comparison.append(res.data[0])
        else:
            comparison.append({
                "entity": entity_name,
                "total_mentions": 0,
                "positive_pct": 0,
                "negative_pct": 0,
                "neutral_pct": 0,
                "top_key_phrases": []
            })

    comparison.sort(key=lambda x: x.get("total_mentions", 0), reverse=True)
    return {"comparison": comparison}


@router.get("/trend")
def trend(
    entity: str = Query(None),
    weeks: int = Query(4, le=12)
):
    """
    Trend data for one or all entities.
    If entity not specified, returns Compoundexpress trend by default.
    """
    supabase = get_supabase()
    entity_name = entity or "Compoundexpress"

    res = supabase.table("sc_weekly_summaries") \
        .select("week_start,week_end,total_mentions,"
                "positive_pct,negative_pct,neutral_pct,mixed_pct") \
        .eq("entity", entity_name) \
        .order("week_start", desc=True) \
        .limit(weeks) \
        .execute()

    return {
        "entity": entity_name,
        "weeks": list(reversed(res.data or []))
    }


@router.get("/entities")
def entities():
    """Returns the list of monitored entities."""
    return {"entities": ENTITY_NAMES}


@router.get("/platforms")
def platforms():
    """Returns the distinct platform values seen across stored mentions."""
    supabase = get_supabase()
    res = supabase.table("sc_sentiment_records") \
        .select("platform") \
        .execute()
    seen = sorted({r["platform"] for r in (res.data or []) if r.get("platform")})
    return {"platforms": seen}


@router.get("/runs")
def runs(limit: int = Query(5)):
    supabase = get_supabase()
    res = supabase.table("sc_collection_runs") \
        .select("*") \
        .order("started_at", desc=True) \
        .limit(limit) \
        .execute()
    return {"runs": res.data or []}


@router.get("/daily-mentions")
def daily_mentions(
    date_from: str = Query(None),
    date_to: str = Query(None),
    entity: str = Query(None),
    platform: str = Query(None),
    sentiment: str = Query(None),
    date_field: str = Query("published_at"),
    limit: int = Query(500, le=1000)
):
    """
    All mentions across all companies, optionally filtered by date range and entity.
    date_from/date_to are ISO date strings (YYYY-MM-DD).
    date_field controls which timestamp is used for filtering:
      - "published_at" (default): filters by the article publish date only;
        records without a published_at are excluded when date filters are active.
      - "collected_at": filters by when we ran the collection.
    """
    from dateutil import parser as dateparser

    supabase = get_supabase()
    q = supabase.table("sc_sentiment_records") \
        .select("*") \
        .order("classified_at", desc=True)

    if entity:
        q = q.eq("entity", entity)
    if platform:
        q = q.eq("platform", platform)
    if sentiment:
        q = q.eq("sentiment", sentiment)

    res = q.limit(limit).execute()
    records = res.data or []

    raw_ids = [r["raw_mention_id"] for r in records if r.get("raw_mention_id")]
    raw_by_id = _fetch_raw_by_id(supabase, raw_ids) if raw_ids else {}

    for r in records:
        raw = raw_by_id.get(r.get("raw_mention_id"), {})
        r["source_url"] = raw.get("source_url")
        r["collected_at"] = raw.get("collected_at")
        r["is_first_party"] = is_first_party(r["source_url"], r.get("entity"))

    if date_from or date_to:
        try:
            dt_from = dateparser.parse(date_from).date() if date_from else None
            dt_to = dateparser.parse(date_to).date() if date_to else None
        except Exception:
            dt_from = dt_to = None

        filtered = []
        for r in records:
            if date_field == "collected_at":
                date_str = r.get("collected_at")
            else:
                date_str = r.get("published_at")
            if not date_str:
                continue
            try:
                dt = dateparser.parse(date_str).date()
                if dt_from and dt < dt_from:
                    continue
                if dt_to and dt > dt_to:
                    continue
                filtered.append(r)
            except Exception:
                pass
        records = filtered

    return {"mentions": records, "count": len(records), "date_field": date_field, "platform": platform}
