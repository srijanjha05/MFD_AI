import os
import re
from collections import Counter
from datetime import date, datetime, timedelta, timezone

from backend.ai.gemini_client import GeminiClient
from backend.ai.groq_client import GroqClient
from backend.ai.prompt_builder import PromptBuilder
from backend.db.supabase_client import get_supabase

# Same provider switch as backend/competitor/digest_generator.py — this is
# internal intelligence content, run as a slim direct LLM call, not through
# ContentPipeline/ComplianceChecker.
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

TOP_N_QUERIES = 5
FALLBACK_NO_QUERIES = "No queries recorded this week"


class PlatformIntelligenceDigest:
    def __init__(self):
        self.prompt_builder = PromptBuilder()
        provider = os.environ.get("LLM_PROVIDER", "gemini")
        self.llm_client = LLM_CLIENTS.get(provider, GeminiClient)()

    def run_for_all_rms(self) -> list[dict]:
        supabase = get_supabase()
        rms = supabase.table("rm_records").select("id,rm_name").execute().data

        results = []
        for rm in rms:
            results.append(self.run_for_rm(rm["id"]))
        return results

    def run_for_rm(self, rm_id: str) -> dict:
        supabase = get_supabase()
        rm_row = supabase.table("rm_records").select("rm_name").eq("id", rm_id).execute().data
        rm_name = rm_row[0]["rm_name"] if rm_row else "Unknown RM"

        today = date.today()
        week_start = today - timedelta(days=6)

        query_data = self._aggregate_queries(rm_id)
        adoption_shifts = self._detect_adoption_shifts(rm_id)

        ai_summary = self._generate_summary(
            rm_name=rm_name,
            query_data=query_data,
            adoption_shifts=adoption_shifts,
            week_start=week_start.strftime("%d %b %Y"),
            week_end=today.strftime("%d %b %Y"),
        )

        digest = self._store_digest(
            rm_id=rm_id,
            week_start=week_start.isoformat(),
            week_end=today.isoformat(),
            query_data=query_data,
            adoption_shifts=adoption_shifts,
            ai_summary=ai_summary,
        )

        self._update_snapshots(rm_id)

        digest["rm_name"] = rm_name
        digest["query_count"] = query_data["query_count"]
        digest["adoption_shifts"] = adoption_shifts
        return digest

    def _aggregate_queries(self, rm_id: str) -> dict:
        supabase = get_supabase()

        mfd_accounts = (
            supabase.table("mfd_accounts").select("id").eq("rm_id", rm_id).execute().data
        )
        mfd_ids = [m["id"] for m in mfd_accounts]
        mfd_count = len(mfd_ids)

        if not mfd_ids:
            return {"top_queries": [], "query_count": 0, "mfd_count": 0, "full_frequency": {}}

        usage_rows = (
            supabase.table("usage_records")
            .select("top_ai_search_queries")
            .in_("client_id", mfd_ids)
            .execute()
            .data
        )

        all_queries = []
        for row in usage_rows:
            all_queries.extend(row.get("top_ai_search_queries") or [])

        if not all_queries:
            return {"top_queries": [], "query_count": 0, "mfd_count": mfd_count, "full_frequency": {}}

        frequency = Counter(all_queries)
        top_queries = [term for term, _ in frequency.most_common(TOP_N_QUERIES)]

        return {
            "top_queries": top_queries,
            "query_count": len(all_queries),
            "mfd_count": mfd_count,
            "full_frequency": dict(frequency),
        }

    def _detect_adoption_shifts(self, rm_id: str) -> dict:
        supabase = get_supabase()

        mfd_accounts = (
            supabase.table("mfd_accounts").select("id,mfd_name").eq("rm_id", rm_id).execute().data
        )
        mfd_ids = [m["id"] for m in mfd_accounts]
        names_by_id = {m["id"]: m["mfd_name"] for m in mfd_accounts}

        if not mfd_ids:
            return {
                "newly_adopted_ai": [],
                "newly_adopted_nft": [],
                "still_not_adopted_ai": 0,
                "still_not_adopted_nft": 0,
                "description": "No MFDs in this RM's book.",
            }

        usage_rows = (
            supabase.table("usage_records")
            .select(
                "client_id,has_used_ai_assistant,ai_assistant_adoption_snapshot,"
                "has_used_nft_feature,nft_adoption_snapshot,snapshot_taken_at"
            )
            .in_("client_id", mfd_ids)
            .execute()
            .data
        )

        is_first_run = all(row.get("snapshot_taken_at") is None for row in usage_rows)

        if is_first_run:
            return {
                "newly_adopted_ai": [],
                "newly_adopted_nft": [],
                "still_not_adopted_ai": sum(1 for r in usage_rows if not r["has_used_ai_assistant"]),
                "still_not_adopted_nft": sum(1 for r in usage_rows if not r["has_used_nft_feature"]),
                "description": "First run — baseline captured. Adoption shifts will show from next week's digest.",
            }

        newly_adopted_ai = [
            names_by_id.get(r["client_id"], "Unknown")
            for r in usage_rows
            if r["has_used_ai_assistant"] and not r.get("ai_assistant_adoption_snapshot")
        ]
        newly_adopted_nft = [
            names_by_id.get(r["client_id"], "Unknown")
            for r in usage_rows
            if r["has_used_nft_feature"] and not r.get("nft_adoption_snapshot")
        ]
        still_not_adopted_ai = sum(1 for r in usage_rows if not r["has_used_ai_assistant"])
        still_not_adopted_nft = sum(1 for r in usage_rows if not r["has_used_nft_feature"])

        description_parts = []
        if newly_adopted_ai:
            description_parts.append(
                f"{len(newly_adopted_ai)} MFDs adopted the AI Assistant this week "
                f"({', '.join(newly_adopted_ai)})."
            )
        if newly_adopted_nft:
            description_parts.append(
                f"{len(newly_adopted_nft)} MFDs adopted the NFT feature this week "
                f"({', '.join(newly_adopted_nft)})."
            )
        if still_not_adopted_ai:
            description_parts.append(f"{still_not_adopted_ai} MFDs still haven't tried the AI Assistant.")
        if still_not_adopted_nft:
            description_parts.append(f"{still_not_adopted_nft} MFDs still haven't tried the NFT feature.")
        if not description_parts:
            description_parts.append("No adoption shifts this week.")

        return {
            "newly_adopted_ai": newly_adopted_ai,
            "newly_adopted_nft": newly_adopted_nft,
            "still_not_adopted_ai": still_not_adopted_ai,
            "still_not_adopted_nft": still_not_adopted_nft,
            "description": " ".join(description_parts),
        }

    def _generate_summary(
        self,
        rm_name: str,
        query_data: dict,
        adoption_shifts: dict,
        week_start: str,
        week_end: str,
    ) -> str:
        top_queries_str = ", ".join(query_data["top_queries"]) if query_data["top_queries"] else FALLBACK_NO_QUERIES

        fallback = (
            f"This week, {query_data['mfd_count']} MFDs in your book generated "
            f"{query_data['query_count']} AI queries. Top topics: {top_queries_str}. "
            f"{adoption_shifts['description']}"
        )

        if query_data["query_count"] == 0:
            return fallback

        vars = {
            "rm_name": rm_name,
            "top_queries": top_queries_str,
            "query_count": query_data["query_count"],
            "mfd_count": query_data["mfd_count"],
            "adoption_shifts": adoption_shifts["description"],
            "week_start": week_start,
            "week_end": week_end,
        }

        try:
            prompt = self.prompt_builder.build("platform_intelligence_digest", vars)
            raw = self.llm_client.generate(prompt, template_name="platform_intelligence_digest")
        except (RuntimeError, ValueError):
            return fallback

        return self._lightweight_check(raw.strip())

    def _lightweight_check(self, text: str) -> str:
        cleaned = text
        for phrase in COMPARISON_PHRASES:
            cleaned = re.sub(re.escape(phrase), "[comparison removed]", cleaned, flags=re.IGNORECASE)
        for phrase in PREDICTION_PHRASES:
            cleaned = re.sub(re.escape(phrase), "[prediction removed]", cleaned, flags=re.IGNORECASE)
        return cleaned

    def _store_digest(
        self,
        rm_id: str,
        week_start: str,
        week_end: str,
        query_data: dict,
        adoption_shifts: dict,
        ai_summary: str,
    ) -> dict:
        supabase = get_supabase()

        row = (
            supabase.table("platform_digest_records")
            .upsert(
                {
                    "rm_id": rm_id,
                    "week_start": week_start,
                    "week_end": week_end,
                    "top_queries": query_data["top_queries"],
                    "query_count": query_data["query_count"],
                    "mfd_count": query_data["mfd_count"],
                    "adoption_shifts": adoption_shifts,
                    "ai_summary": ai_summary,
                    "raw_data": query_data["full_frequency"],
                },
                on_conflict="rm_id,week_start",
            )
            .execute()
            .data[0]
        )
        return row

    def _update_snapshots(self, rm_id: str) -> None:
        supabase = get_supabase()

        mfd_accounts = (
            supabase.table("mfd_accounts").select("id").eq("rm_id", rm_id).execute().data
        )
        mfd_ids = [m["id"] for m in mfd_accounts]
        if not mfd_ids:
            return

        usage_rows = (
            supabase.table("usage_records")
            .select("id,client_id,has_used_ai_assistant,has_used_nft_feature")
            .in_("client_id", mfd_ids)
            .execute()
            .data
        )

        now = datetime.now(timezone.utc).isoformat()
        for row in usage_rows:
            supabase.table("usage_records").update(
                {
                    "ai_assistant_adoption_snapshot": row["has_used_ai_assistant"],
                    "nft_adoption_snapshot": row["has_used_nft_feature"],
                    "snapshot_taken_at": now,
                }
            ).eq("id", row["id"]).execute()

    def get_latest_for_rm(self, rm_id: str) -> dict | None:
        supabase = get_supabase()
        rows = (
            supabase.table("platform_digest_records")
            .select("*")
            .eq("rm_id", rm_id)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
            .data
        )
        return rows[0] if rows else None

    def get_history_for_rm(self, rm_id: str, limit: int = 4) -> list[dict]:
        supabase = get_supabase()
        return (
            supabase.table("platform_digest_records")
            .select("*")
            .eq("rm_id", rm_id)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
            .data
        )
