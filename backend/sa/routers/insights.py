"""
/api/sa/insights endpoints

GET /opportunities      — negative/mixed-sentiment complaint themes for
                           RedVision and Investwell, each paired with a
                           suggested opportunity for Compoundexpress to
                           capitalize on that competitor gap.
GET /praise-patterns     — positive-sentiment praise themes for every
                           monitored entity (why people like what they like).

Both endpoints aggregate real sc_sentiment_records rows (aspect/key_phrase
counts + a sample of raw_text) and hand that aggregate to Groq to name
themes — the LLM is grounded to only the supplied data, not asked to
invent complaints/praise from general knowledge. First-party mentions (the
entity's own blog posts, social accounts, app-store listing — see
backend/sa/first_party.py) are excluded before any of that aggregation:
otherwise "why do people like Compoundexpress" would just be answering with
Compoundexpress's own marketing copy about itself.
"""
import json
import os
import re
from collections import Counter
from datetime import datetime, timedelta, timezone

import requests
from dateutil import parser as dateparser
from fastapi import APIRouter, Query

from backend.sa.db.client import get_supabase
from backend.sa.entities import ENTITY_NAMES, ENTITY_DESCRIPTIONS
from backend.sa.first_party import is_first_party

router = APIRouter()

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"

COMPETITOR_NAMES = [n for n in ENTITY_NAMES if n != "Compoundexpress"]
MAX_SNIPPETS = 25
OPPORTUNITIES_MAX_AGE_DAYS = 90


def _fetch_source_urls(supabase, raw_mention_ids: list) -> dict:
    """Maps sc_raw_mentions.id -> source_url, batched to avoid URL length limits."""
    result = {}
    ids = [i for i in set(raw_mention_ids) if i]
    for i in range(0, len(ids), 100):
        batch = ids[i:i + 100]
        res = supabase.table("sc_raw_mentions").select("id,source_url").in_("id", batch).execute()
        for r in (res.data or []):
            result[r["id"]] = r.get("source_url")
    return result


def _filter_by_age(records: list, max_age_days: int) -> list:
    """Keeps only records published (or, when no published_at is recorded,
    collected/classified) within the last max_age_days — so analysis reflects
    current reality rather than being dragged down by long-dead complaints
    or stale praise."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=max_age_days)
    recent = []
    for r in records:
        date_str = r.get("published_at") or r.get("classified_at")
        if not date_str:
            continue
        try:
            dt = dateparser.parse(date_str)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        except Exception:
            continue
        if dt >= cutoff:
            recent.append(r)
    return recent


def _fetch_records(supabase, entity: str, sentiments: list, max_age_days: int = None) -> list:
    """Fetches sc_sentiment_records rows, resolves each one's source_url, and
    drops first-party mentions (the entity's own site/social/app-store
    listing) — those are self-published marketing, not independent
    sentiment, and would otherwise dominate a "why do people like/dislike
    X" analysis. Each surviving record gets a "source_url" key attached.
    When max_age_days is set, also drops anything older than that (see
    _filter_by_age)."""
    res = supabase.table("sc_sentiment_records") \
        .select("entity,sentiment,aspect,key_phrase,raw_text,raw_mention_id,platform,published_at,classified_at") \
        .eq("entity", entity) \
        .in_("sentiment", sentiments) \
        .execute()
    records = res.data or []

    if max_age_days is not None:
        records = _filter_by_age(records, max_age_days)

    raw_ids = [r.get("raw_mention_id") for r in records if r.get("raw_mention_id")]
    url_by_raw_id = _fetch_source_urls(supabase, raw_ids)

    filtered = []
    for r in records:
        url = url_by_raw_id.get(r.get("raw_mention_id"))
        if is_first_party(url, entity, r.get("raw_text")):
            continue
        r["source_url"] = url
        filtered.append(r)
    return filtered


def _resolve_evidence(themes: list, snippets: list, key: str = "evidence_indices") -> list:
    """Replaces the LLM-returned 1-based snippet indices with real, clickable
    evidence — the actual quote and source_url — so the theme can be
    verified against the mentions that produced it. Invalid/missing indices
    are silently dropped rather than fabricated."""
    for theme in themes:
        indices = theme.pop(key, None) or []
        evidence = []
        for idx in indices:
            try:
                snippet = snippets[int(idx) - 1]
            except (ValueError, TypeError, IndexError):
                continue
            url = snippet.get("source_url")
            if not url:
                continue
            evidence.append({
                "quote": (snippet.get("raw_text") or "")[:220],
                "source_url": url,
                "platform": snippet.get("platform"),
            })
        theme["evidence"] = evidence
    return themes


def _sample_snippets(records: list, limit: int = MAX_SNIPPETS) -> list:
    """Prefer records with a key_phrase (more informative), dedup identical text."""
    seen = set()
    prioritized = [r for r in records if r.get("key_phrase")] + \
                  [r for r in records if not r.get("key_phrase")]
    out = []
    for r in prioritized:
        text = (r.get("raw_text") or "").strip()
        if not text or text in seen:
            continue
        seen.add(text)
        out.append(r)
        if len(out) >= limit:
            break
    return out


def _extract_json(text: str):
    """Groq sometimes wraps JSON in prose or markdown fences — pull out the array/object."""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
    try:
        return json.loads(text)
    except Exception:
        pass
    match = re.search(r"(\[.*\]|\{.*\})", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except Exception:
            return None
    return None


def _call_groq(prompt: str, max_tokens: int = 900):
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        return None
    try:
        r = requests.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={
                "model": GROQ_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
                "max_tokens": max_tokens,
            },
            timeout=30,
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"[Insights] Groq error: {e}")
        return None


def _numbered_snippets(snippets: list) -> str:
    return "\n".join(f'[{i}] ({r["sentiment"]}) {r["raw_text"][:280]}' for i, r in enumerate(snippets, 1)) \
        or "No sample text available."


def _complaint_prompt(entity: str, aspect_counts: Counter, phrase_counts: Counter, snippets: list) -> str:
    description = ENTITY_DESCRIPTIONS.get(entity, entity)
    aspects_text = ", ".join(f"{a} ({c})" for a, c in aspect_counts.most_common(6)) or "none recorded"
    phrases_text = ", ".join(f'"{p}" ({c})' for p, c in phrase_counts.most_common(8)) or "none recorded"
    snippet_text = _numbered_snippets(snippets)

    return f"""You are a competitive intelligence analyst for Compoundexpress, an Indian mutual fund \
distribution (MFD) platform. Below is negative/mixed-sentiment feedback from the last {OPPORTUNITIES_MAX_AGE_DAYS} \
days about a competitor, {entity} ({description}).

AGGREGATE DATA (from {len(snippets)} sampled mentions):
- Most-flagged aspects: {aspects_text}
- Recurring key phrases: {phrases_text}

SAMPLE MENTIONS (numbered [1]..[{len(snippets)}]):
{snippet_text}

TASK: Identify the top 3-5 distinct complaint themes users have about {entity}, grounded only in the data \
above (do not invent issues not evidenced here). Mentions that are already-known first-party sources have \
been removed, but a few may slip through (e.g. a social post with no captured author) — if a sample mention \
reads like {entity}'s own marketing copy or official bio (first-person brand voice, campaign taglines, \
"Welcome to X" style intros) rather than an independent user's complaint, do not use it as evidence. For \
each theme, also propose one concrete opportunity for Compoundexpress to differentiate itself by addressing \
that same gap. For each theme, also list the numbers (from the SAMPLE MENTIONS above) of the 1-3 mentions \
that best evidence it, so the theme can be verified against the original source.

Respond with ONLY a JSON array, no prose, no markdown fences, in this exact shape:
[
  {{
    "issue": "short theme name, e.g. 'Slow customer support response'",
    "detail": "1-2 sentence explanation grounded in the sample mentions",
    "opportunity_for_ce": "1-2 sentence concrete action Compoundexpress could take",
    "evidence_indices": [2, 7]
  }}
]"""


def _praise_prompt(entity: str, aspect_counts: Counter, phrase_counts: Counter, snippets: list) -> str:
    description = ENTITY_DESCRIPTIONS.get(entity, entity)
    aspects_text = ", ".join(f"{a} ({c})" for a, c in aspect_counts.most_common(6)) or "none recorded"
    phrases_text = ", ".join(f'"{p}" ({c})' for p, c in phrase_counts.most_common(8)) or "none recorded"
    snippet_text = _numbered_snippets(snippets)

    return f"""You are a competitive intelligence analyst for Compoundexpress, an Indian mutual fund \
distribution (MFD) platform. Below is positive-sentiment feedback collected about {entity} ({description}).

AGGREGATE DATA (from {len(snippets)} sampled mentions):
- Most-praised aspects: {aspects_text}
- Recurring key phrases: {phrases_text}

SAMPLE MENTIONS (numbered [1]..[{len(snippets)}]):
{snippet_text}

TASK: Identify the top 3-5 distinct categories of praise for {entity}, grounded only in the data above (do \
not invent anything not evidenced here). Mentions that are already-known first-party sources have been \
removed, but a few may slip through (e.g. a social post with no captured author) — if a sample mention \
reads like {entity}'s own marketing copy or official bio (first-person brand voice, campaign taglines, \
"Welcome to X" style intros, app-store self-description) rather than an independent user's opinion, do not \
use it as evidence of genuine customer praise. For each category, explain briefly why users like it, and \
list the numbers (from the SAMPLE MENTIONS above) of the 1-3 mentions that best evidence it, so the \
category can be verified against the original source.

Respond with ONLY a JSON array, no prose, no markdown fences, in this exact shape:
[
  {{
    "category": "short theme name, e.g. 'Fast onboarding'",
    "detail": "1-2 sentence explanation grounded in the sample mentions",
    "evidence_indices": [1, 4]
  }}
]"""


def _fallback_themes(aspect_counts: Counter, kind: str) -> list:
    if not aspect_counts:
        return []
    if kind == "complaints":
        return [
            {
                "issue": a,
                "detail": f"Flagged in {c} negative/mixed mentions.",
                "opportunity_for_ce": "Review these mentions manually to define a concrete response.",
                "evidence": [],
            }
            for a, c in aspect_counts.most_common(5)
        ]
    return [
        {"category": a, "detail": f"Praised in {c} positive mentions.", "evidence": []}
        for a, c in aspect_counts.most_common(5)
    ]


def _get_cached(supabase, insight_type: str, entity: str):
    """Returns the cached row for (insight_type, entity), or None if there's
    no cache yet or the sc_insight_cache table hasn't been migrated in."""
    try:
        res = supabase.table("sc_insight_cache") \
            .select("*") \
            .eq("insight_type", insight_type) \
            .eq("entity", entity) \
            .limit(1) \
            .execute()
        rows = res.data or []
        return rows[0] if rows else None
    except Exception as e:
        print(f"[Insights] Cache read skipped ({insight_type}/{entity}): {e}")
        return None


def _save_cache(supabase, insight_type: str, entity: str, analyzed_mentions: int, payload: list):
    try:
        supabase.table("sc_insight_cache").upsert({
            "insight_type": insight_type,
            "entity": entity,
            "analyzed_mentions": analyzed_mentions,
            "payload": payload,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }, on_conflict="insight_type,entity").execute()
    except Exception as e:
        print(f"[Insights] Cache write skipped ({insight_type}/{entity}): {e}")


@router.get("/opportunities")
def opportunities(refresh: bool = Query(False)):
    """
    Complaint themes are drawn only from mentions published (or, lacking a
    publish date, collected) within the last OPPORTUNITIES_MAX_AGE_DAYS —
    old, resolved complaints shouldn't drive today's opportunity list.

    Groq is only called when there's no cached result yet for an entity, or
    when refresh=true is explicitly passed (the "Refresh analysis" button) —
    otherwise this serves the last generated result from sc_insight_cache so
    opening the tab repeatedly doesn't re-burn API calls each time.
    """
    supabase = get_supabase()
    results = []

    for entity in COMPETITOR_NAMES:
        cached = None if refresh else _get_cached(supabase, "opportunities", entity)
        if cached:
            results.append({
                "entity": entity,
                "analyzed_mentions": cached.get("analyzed_mentions", 0),
                "themes": cached.get("payload") or [],
                "generated_at": cached.get("generated_at"),
                "cached": True,
                "window_days": OPPORTUNITIES_MAX_AGE_DAYS,
            })
            continue

        records = _fetch_records(supabase, entity, ["negative", "mixed"], max_age_days=OPPORTUNITIES_MAX_AGE_DAYS)
        aspect_counts = Counter(r.get("aspect") or "general" for r in records)
        phrase_counts = Counter(
            (r.get("key_phrase") or "").strip() for r in records if (r.get("key_phrase") or "").strip()
        )
        snippets = _sample_snippets(records)

        themes = None
        if snippets:
            raw = _call_groq(_complaint_prompt(entity, aspect_counts, phrase_counts, snippets))
            if raw:
                parsed = _extract_json(raw)
                if isinstance(parsed, list):
                    themes = _resolve_evidence(parsed, snippets)

        if themes is None:
            themes = _fallback_themes(aspect_counts, "complaints")

        _save_cache(supabase, "opportunities", entity, len(records), themes)
        results.append({
            "entity": entity,
            "analyzed_mentions": len(records),
            "themes": themes,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "cached": False,
            "window_days": OPPORTUNITIES_MAX_AGE_DAYS,
        })

    return {"competitors": results}


@router.get("/praise-patterns")
def praise_patterns(refresh: bool = Query(False)):
    """Same cache-first behavior as /opportunities — see that docstring."""
    supabase = get_supabase()
    results = []

    for entity in ENTITY_NAMES:
        cached = None if refresh else _get_cached(supabase, "praise_patterns", entity)
        if cached:
            results.append({
                "entity": entity,
                "analyzed_mentions": cached.get("analyzed_mentions", 0),
                "categories": cached.get("payload") or [],
                "generated_at": cached.get("generated_at"),
                "cached": True,
            })
            continue

        records = _fetch_records(supabase, entity, ["positive"])
        aspect_counts = Counter(r.get("aspect") or "general" for r in records)
        phrase_counts = Counter(
            (r.get("key_phrase") or "").strip() for r in records if (r.get("key_phrase") or "").strip()
        )
        snippets = _sample_snippets(records)

        categories = None
        if snippets:
            raw = _call_groq(_praise_prompt(entity, aspect_counts, phrase_counts, snippets))
            if raw:
                parsed = _extract_json(raw)
                if isinstance(parsed, list):
                    categories = _resolve_evidence(parsed, snippets)

        if categories is None:
            categories = _fallback_themes(aspect_counts, "praise")

        _save_cache(supabase, "praise_patterns", entity, len(records), categories)
        results.append({
            "entity": entity,
            "analyzed_mentions": len(records),
            "categories": categories,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "cached": False,
        })

    return {"entities": results}
