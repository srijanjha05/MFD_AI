import os
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional
from backend.sa.first_party import is_first_party

router = APIRouter()

DEFAULT_TO = "srijanjha2005@gmail.com"
FROM_EMAIL = "onboarding@resend.dev"


class SendMentionsRequest(BaseModel):
    to_email: Optional[str] = DEFAULT_TO
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    mentions: List[dict] = []


class SendWhatsNewRequest(BaseModel):
    to_email: Optional[str] = DEFAULT_TO


@router.post("/send-daily-mentions")
def send_daily_mentions(body: SendMentionsRequest):
    """
    Sends the provided mentions as a formatted email via Resend.
    Groups mentions by entity and lists source URLs.
    """
    try:
        import resend
    except ImportError:
        return {"status": "error", "message": "resend package not installed. Run: pip install resend"}

    api_key = os.environ.get("RESEND_API_KEY")
    if not api_key:
        return {"status": "error", "message": "RESEND_API_KEY not set in environment"}

    resend.api_key = api_key

    mentions = body.mentions
    to_email = body.to_email or DEFAULT_TO

    date_label = ""
    if body.date_from and body.date_to:
        date_label = f"{body.date_from} to {body.date_to}"
    elif body.date_from:
        date_label = f"from {body.date_from}"
    elif body.date_to:
        date_label = f"up to {body.date_to}"
    else:
        date_label = "all dates"

    by_entity: dict = {}
    for m in mentions:
        entity = m.get("entity", "Unknown")
        if entity not in by_entity:
            by_entity[entity] = []
        by_entity[entity].append(m)

    html_parts = [
        '<div style="font-family:sans-serif;max-width:700px;margin:0 auto;color:#1a1a1a;">',
        f'<h2 style="color:#1d4ed8;margin-bottom:4px;">Daily Mentions Report</h2>',
        f'<p style="color:#6b7280;margin-top:0;font-size:14px;">Date range: <strong>{date_label}</strong> &nbsp;·&nbsp; '
        f'<strong>{len(mentions)}</strong> total mentions across <strong>{len(by_entity)}</strong> companies</p>',
        '<hr style="border:none;border-top:1px solid #e5e7eb;margin:16px 0;">',
    ]

    SENTIMENT_COLORS = {
        "positive": "#16a34a",
        "negative": "#dc2626",
        "neutral": "#6b7280",
        "mixed": "#d97706",
    }

    for entity, items in sorted(by_entity.items()):
        pos = sum(1 for m in items if m.get("sentiment") == "positive")
        neg = sum(1 for m in items if m.get("sentiment") == "negative")
        total = len(items)
        html_parts.append(
            f'<h3 style="margin:20px 0 8px;color:#111827;">{entity} '
            f'<span style="font-size:13px;font-weight:normal;color:#6b7280;">'
            f'({total} mention{"s" if total != 1 else ""} · {round(pos/total*100)}% positive · {round(neg/total*100)}% negative)'
            f'</span></h3>'
        )
        html_parts.append('<ul style="margin:0;padding-left:20px;">')
        for m in items:
            url = m.get("source_url") or ""
            sentiment = m.get("sentiment", "neutral")
            color = SENTIMENT_COLORS.get(sentiment, "#6b7280")
            platform = m.get("platform") or m.get("source") or ""
            phrase = m.get("key_phrase") or ""
            pub_date = (m.get("published_at") or m.get("collected_at") or "")[:10]
            first_party = is_first_party(url, entity)

            html_parts.append(
                f'<li style="margin-bottom:8px;font-size:13px;">'
                f'<span style="color:{color};font-weight:600;text-transform:capitalize;">[{sentiment}]</span> '
            )
            if first_party:
                html_parts.append(
                    '<span style="background:#fef9c3;color:#854d0e;font-size:10px;font-weight:700;'
                    'padding:1px 6px;border-radius:4px;border:1px solid #fde047;'
                    'text-transform:uppercase;letter-spacing:0.5px;margin-right:4px;">1st Party</span>'
                )
            if url:
                html_parts.append(
                    f'<a href="{url}" style="color:#2563eb;word-break:break-all;">{url}</a>'
                )
            else:
                html_parts.append(f'<span style="color:#9ca3af;">(no URL)</span>')
            if platform:
                html_parts.append(f' <span style="color:#9ca3af;">· {platform}</span>')
            if pub_date:
                html_parts.append(f' <span style="color:#9ca3af;">· {pub_date}</span>')
            if phrase:
                html_parts.append(f'<br><em style="color:#374151;font-size:12px;">"{phrase}"</em>')
            html_parts.append('</li>')
        html_parts.append('</ul>')

    html_parts.append(
        '<hr style="border:none;border-top:1px solid #e5e7eb;margin:24px 0 16px;">'
        '<p style="font-size:11px;color:#9ca3af;">Sent by MFD Competitive Intelligence — SA Module</p>'
        '</div>'
    )

    html = "".join(html_parts)

    subject = f"Daily Mentions Report — {date_label} ({len(mentions)} mentions)"

    try:
        result = resend.Emails.send({
            "from": FROM_EMAIL,
            "to": to_email,
            "subject": subject,
            "html": html,
        })
        return {"status": "sent", "resend_id": result.get("id"), "to": to_email, "count": len(mentions)}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@router.post("/send-whats-new")
def send_whats_new(body: SendWhatsNewRequest):
    """
    Generates the What's New digest for all entities and sends it as a
    formatted HTML email via Resend.
    """
    try:
        import resend
    except ImportError:
        return {"status": "error", "message": "resend package not installed"}

    api_key = os.environ.get("RESEND_API_KEY")
    if not api_key:
        return {"status": "error", "message": "RESEND_API_KEY not set"}

    resend.api_key = api_key
    to_email = body.to_email or DEFAULT_TO

    # Fetch digest data (use the raw helper, not the FastAPI route wrapper)
    from backend.sa.routers.news import _build_digests
    digest_response = _build_digests()
    digests = digest_response.get("digests", [])

    from datetime import date
    today = date.today().strftime("%d %b %Y")

    ENTITY_COLORS = {
        "Compoundexpress": "#2563eb",
        "Investwell":      "#059669",
        "RedVision":       "#0ea5e9",
        "Wylth":           "#d946ef",
    }

    html_parts = [
        '<div style="font-family:sans-serif;max-width:700px;margin:0 auto;color:#1a1a1a;">',
        f'<h2 style="color:#1d4ed8;margin-bottom:4px;">What\'s New in MFD Fintech</h2>',
        f'<p style="color:#6b7280;margin-top:0;font-size:14px;">Intelligence brief · <strong>{today}</strong></p>',
        '<hr style="border:none;border-top:1px solid #e5e7eb;margin:16px 0;">',
    ]

    entities_with_content = 0
    for d in digests:
        entity = d.get("entity", "")
        article = d.get("article")
        sources = d.get("sources") or []
        latest_date = (d.get("latest_date") or "")[:10]
        color = ENTITY_COLORS.get(entity, "#6b7280")

        if not article:
            continue
        entities_with_content += 1

        # Entity header
        html_parts.append(
            f'<div style="margin:24px 0 0;">'
            f'<h3 style="margin:0 0 4px;font-size:16px;">'
            f'<span style="display:inline-block;width:10px;height:10px;border-radius:50%;'
            f'background:{color};margin-right:8px;vertical-align:middle;"></span>'
            f'{entity}'
            f'</h3>'
        )
        if latest_date:
            html_parts.append(
                f'<p style="margin:0 0 10px;font-size:12px;color:#9ca3af;">Latest signal: {latest_date}</p>'
            )

        # AI article — each newline-separated paragraph
        paragraphs = [p.strip() for p in article.split("\n") if p.strip()]
        for para in paragraphs:
            html_parts.append(
                f'<p style="margin:0 0 10px;font-size:14px;line-height:1.6;color:#111827;">{para}</p>'
            )

        # Source links
        if sources:
            html_parts.append(
                '<p style="margin:10px 0 4px;font-size:12px;font-weight:600;color:#6b7280;'
                'text-transform:uppercase;letter-spacing:0.5px;">Sources</p>'
                '<ul style="margin:0 0 8px;padding-left:18px;">'
            )
            for s in sources[:6]:
                url = s.get("url") or ""
                title = s.get("title") or url
                pub = s.get("publication") or ""
                pub_date = (s.get("date") or "")[:10]
                meta = " · ".join(filter(None, [pub, pub_date]))
                html_parts.append(
                    f'<li style="margin-bottom:5px;font-size:12px;">'
                    f'<a href="{url}" style="color:#2563eb;">{title[:70]}</a>'
                    + (f' <span style="color:#9ca3af;">· {meta}</span>' if meta else "")
                    + '</li>'
                )
            html_parts.append('</ul>')

        html_parts.append(
            '<hr style="border:none;border-top:1px solid #f3f4f6;margin:16px 0 0;">'
            '</div>'
        )

    html_parts.append(
        '<p style="font-size:11px;color:#9ca3af;margin-top:24px;">'
        'Sent by MFD Competitive Intelligence — SA Module</p>'
        '</div>'
    )

    html = "".join(html_parts)
    subject = f"What's New in MFD Fintech — {today}"

    try:
        result = resend.Emails.send({
            "from": FROM_EMAIL,
            "to": to_email,
            "subject": subject,
            "html": html,
        })
        return {
            "status": "sent",
            "resend_id": result.get("id"),
            "to": to_email,
            "entities": entities_with_content,
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}
