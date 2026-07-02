from backend.db.supabase_client import get_supabase


class CompanyPostFeed:
    def get_latest(self, limit: int = 10, platform: str | None = None) -> list[dict]:
        supabase = get_supabase()

        query = (
            supabase.table("company_posts")
            .select("*")
            .order("posted_at", desc=True)
            .limit(limit)
        )
        if platform:
            query = query.eq("platform", platform)

        return query.execute().data

    def get_unprocessed(self) -> list[dict]:
        supabase = get_supabase()

        return (
            supabase.table("company_posts")
            .select("*")
            .eq("is_processed", False)
            .order("posted_at", desc=True)
            .execute()
            .data
        )

    def get_by_id(self, post_id: str) -> dict | None:
        supabase = get_supabase()

        rows = supabase.table("company_posts").select("*").eq("id", post_id).execute().data
        return rows[0] if rows else None

    def mark_processed(self, post_id: str) -> None:
        supabase = get_supabase()

        supabase.table("company_posts").update({"is_processed": True}).eq("id", post_id).execute()

    def add_post(
        self,
        platform: str,
        post_theme: str,
        post_summary: str,
        post_url: str | None = None,
    ) -> dict:
        supabase = get_supabase()

        row = supabase.table("company_posts").insert({
            "platform": platform,
            "post_theme": post_theme,
            "post_summary": post_summary,
            "post_url": post_url,
        }).execute().data[0]

        return row
