import os
import re
from datetime import date, datetime, timedelta, timezone

from backend.ai.gemini_client import GeminiClient
from backend.ai.groq_client import GroqClient
from backend.ai.prompt_builder import PromptBuilder
from backend.competitor.relevance_scorer import RelevanceScorer
from backend.db.supabase_client import get_supabase

# See backend/ai/content_pipeline.py — same provider switch, used here as a
# slim direct LLM call (no ContentPipeline/ComplianceChecker — this content
# is internal intelligence, not MFD-facing) so the digest survives Gemini's
# free-tier zero-quota issue without code changes.
LLM_CLIENTS = {
    "gemini": GeminiClient,
    "groq": GroqClient,
}

COMPARISON_PHRASES = [
    "better than",
    "worse than",
    "beats",
    "superior to ce",
    "inferior to ce",
]

PREDICTION_PHRASES = [
    "will definitely",
    "is certain to",
    "guaranteed to",
]

FIGURE_PATTERN = re.compile(r"₹\s?[\d,]+(?:\.\d+)?(?:\s?(?:crore|lakh|cr))?|\d+(?:\.\d+)?%")

TOP_N = 10
FALLBACK_TRUNCATE_LENGTH = 150


class CompetitorDigestGenerator:
    def __init__(self):
        self.prompt_builder = PromptBuilder()
        provider = os.environ.get("LLM_PROVIDER", "gemini")
        self.llm_client = LLM_CLIENTS.get(provider, GeminiClient)()
        self.scorer = RelevanceScorer()

    def generate_weekly_digest(self) -> dict:
        self.scorer.update_scores_in_db()

        all_developments = self._fetch_developments_with_competitor_names()
        all_developments.sort(key=lambda d: -d["relevance_score"])

        top_developments = all_developments[:TOP_N]
        for development in top_developments:
            development["ai_summary"] = self._generate_summary(development)

        by_competitor = {}
        for development in all_developments:
            by_competitor.setdefault(development["competitor_name"], []).append(
                self._public_fields(development)
            )

        score_distribution = self._score_distribution(all_developments)

        content = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "top_developments": [self._public_fields(d) for d in top_developments],
            "by_competitor": by_competitor,
            "score_distribution": score_distribution,
        }

        today = date.today()
        week_start = today - timedelta(days=6)

        supabase = get_supabase()
        row = (
            supabase.table("digest_records")
            .insert(
                {
                    "digest_type": "competitor_weekly",
                    "week_start": week_start.isoformat(),
                    "week_end": today.isoformat(),
                    "content": content,
                    "total_developments": len(all_developments),
                }
            )
            .execute()
            .data[0]
        )
        return row

    def _public_fields(self, development: dict) -> dict:
        fields = {
            "competitor_name": development["competitor_name"],
            "development_type": development["development_type"],
            "summary": development["summary"],
            "relevance_score": development["relevance_score"],
            "detected_date": development["detected_date"],
            "mentioned_amount": development.get("mentioned_amount"),
            "mentioned_amount_unit": development.get("mentioned_amount_unit"),
            "mentioned_currency": development.get("mentioned_currency"),
            "funding_round": development.get("funding_round"),
            "pricing_period": development.get("pricing_period"),
        }
        if "ai_summary" in development:
            fields["ai_summary"] = development["ai_summary"]
        return fields

    def _score_distribution(self, developments: list[dict]) -> dict:
        high = sum(1 for d in developments if d["relevance_score"] >= 70)
        medium = sum(1 for d in developments if 40 <= d["relevance_score"] < 70)
        low = sum(1 for d in developments if d["relevance_score"] < 40)
        return {
            "high (>=70)": high,
            "medium (40-69)": medium,
            "low (<40)": low,
        }

    def _fetch_developments_with_competitor_names(self) -> list[dict]:
        supabase = get_supabase()

        competitors = supabase.table("competitor_records").select("id,competitor_name").execute().data
        names_by_id = {c["id"]: c["competitor_name"] for c in competitors}

        developments = supabase.table("competitor_developments").select("*").execute().data
        for development in developments:
            development["competitor_name"] = names_by_id.get(development["competitor_id"], "Unknown")

        return developments

    def _generate_summary(self, development: dict) -> str:
        vars = {
            "competitor_name": development["competitor_name"],
            "development_type": development["development_type"],
            "summary": development["summary"],
            "detected_date": str(development["detected_date"]),
        }

        try:
            prompt = self.prompt_builder.build("competitor_development_summary", vars)
            raw = self.llm_client.generate(prompt, template_name="competitor_development_summary")
        except RuntimeError:
            return development["summary"][:FALLBACK_TRUNCATE_LENGTH]

        return self._lightweight_check(raw.strip(), development)

    def _lightweight_check(self, text: str, development: dict) -> str:
        cleaned = text

        for phrase in COMPARISON_PHRASES:
            cleaned = re.sub(re.escape(phrase), "[comparison removed]", cleaned, flags=re.IGNORECASE)

        source_summary = development.get("summary", "")

        def _replace_figure(m: re.Match) -> str:
            figure = m.group(0)
            return figure if figure in source_summary else "[figure not verified]"

        cleaned = FIGURE_PATTERN.sub(_replace_figure, cleaned)

        for phrase in PREDICTION_PHRASES:
            cleaned = re.sub(re.escape(phrase), "[prediction removed]", cleaned, flags=re.IGNORECASE)

        return cleaned
