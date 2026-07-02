from datetime import date

from backend.db.supabase_client import get_supabase


class CompetitorWatchlist:
    def get_all(self) -> list[dict]:
        supabase = get_supabase()

        return (
            supabase.table("competitor_records")
            .select("*")
            .order("competitor_name")
            .execute()
            .data
        )

    def get_by_id(self, competitor_id: str) -> dict | None:
        supabase = get_supabase()

        rows = (
            supabase.table("competitor_records")
            .select("*")
            .eq("id", competitor_id)
            .execute()
            .data
        )
        if not rows:
            return None
        competitor = rows[0]

        competitor["developments"] = self.get_developments(competitor_id, limit=1000)
        return competitor

    def get_developments(
        self,
        competitor_id: str,
        development_type: str | None = None,
        limit: int = 20,
    ) -> list[dict]:
        supabase = get_supabase()

        query = (
            supabase.table("competitor_developments")
            .select("*")
            .eq("competitor_id", competitor_id)
            .order("detected_date", desc=True)
            .limit(limit)
        )
        if development_type:
            query = query.eq("development_type", development_type)

        return query.execute().data

    def add_competitor(
        self,
        competitor_name: str,
        category: str,
        tracked_channels: list,
        last_known_feature_set: str | None = None,
        pricing_notes: str | None = None,
        price_min: float | None = None,
        price_max: float | None = None,
        pricing_model: str | None = None,
        pricing_period: str | None = None,
    ) -> dict:
        supabase = get_supabase()

        row = (
            supabase.table("competitor_records")
            .insert(
                {
                    "competitor_name": competitor_name,
                    "category": category,
                    "tracked_channels": tracked_channels,
                    "last_known_feature_set": last_known_feature_set,
                    "pricing_notes": pricing_notes,
                    "price_min": price_min,
                    "price_max": price_max,
                    "pricing_model": pricing_model,
                    "pricing_period": pricing_period,
                }
            )
            .execute()
            .data[0]
        )
        return row

    def remove_competitor(self, competitor_id: str) -> bool:
        supabase = get_supabase()

        existing = (
            supabase.table("competitor_records")
            .select("id")
            .eq("id", competitor_id)
            .execute()
            .data
        )
        if not existing:
            return False

        supabase.table("competitor_developments").delete().eq(
            "competitor_id", competitor_id
        ).execute()
        supabase.table("competitor_records").delete().eq("id", competitor_id).execute()
        return True

    def add_development(
        self,
        competitor_id: str,
        development_type: str,
        summary: str,
        source_url: str | None = None,
        detected_date: str | None = None,
        mentioned_amount: float | None = None,
        mentioned_amount_unit: str | None = None,
        funding_round: str | None = None,
        pricing_period: str | None = None,
    ) -> dict:
        supabase = get_supabase()

        row = (
            supabase.table("competitor_developments")
            .insert(
                {
                    "competitor_id": competitor_id,
                    "development_type": development_type,
                    "summary": summary,
                    "source_url": source_url,
                    "relevance_score": 0,
                    "detected_date": detected_date or date.today().isoformat(),
                    "mentioned_amount": mentioned_amount,
                    "mentioned_amount_unit": mentioned_amount_unit,
                    "funding_round": funding_round,
                    "pricing_period": pricing_period,
                }
            )
            .execute()
            .data[0]
        )
        return row
