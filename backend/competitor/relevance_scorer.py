from datetime import date

from backend.db.supabase_client import get_supabase


class RelevanceScorer:
    # Lowered from the original 90/75/60/55/40/20 — at those values, any
    # "funding" row hit the 100-point ceiling as soon as a small amount or
    # recency bonus applied, masking the real difference between e.g. a
    # ₹15 crore raise and a ₹40 crore raise. Headroom here lets
    # _amount_bonus actually move the score instead of being capped away.
    TYPE_SCORES = {
        "funding": 60,
        "partnership": 50,
        "leadership_change": 40,
        "pricing_change": 35,
        "feature_launch": 25,
        "other": 10,
    }

    # Only the highest matching bonus is applied, not all of them. Note:
    # funding-magnitude phrases ("crore", "raised", "series a/b") were
    # removed from here — they used to award a bonus just for the *word*
    # appearing, regardless of whether the actual figure was ₹2 crore or
    # ₹200 crore. Real magnitude is now read from the structured
    # mentioned_amount/mentioned_amount_unit columns via _amount_bonus().
    SIGNAL_BONUSES = {
        "acquisition": 20,
        "acquired": 20,
        "merger": 20,
        "sebi": 15,
        "amfi": 15,
        "regulatory": 15,
        "integration": 10,
        "partnership": 10,
        "ai": 10,
        "machine learning": 10,
        "launched": 5,
        "new feature": 5,
    }

    # Converts a mentioned_amount in its given unit to lakh-rupee terms, so
    # ₹40 crore and ₹4,000,000 (plain rupees) compare on the same scale.
    UNIT_TO_LAKH = {
        "crore": 100,
        "lakh": 1,
        None: 0.00001,  # plain rupees ÷ 100,000 = lakh
    }

    # Highest applicable bonus based on days since detected_date.
    RECENCY_BONUSES = {
        7: 20,
        14: 10,
        30: 5,
    }

    def score(self, development: dict) -> int:
        base = self.TYPE_SCORES.get(development["development_type"], 0)

        summary_lower = (development.get("summary") or "").lower()
        signal_bonus = max(
            (b for phrase, b in self.SIGNAL_BONUSES.items() if phrase in summary_lower),
            default=0,
        )

        amount_bonus = self._amount_bonus(development)
        recency = self._recency_bonus(development.get("detected_date"))

        return min(base + signal_bonus + amount_bonus + recency, 100)

    def _amount_bonus(self, development: dict) -> int:
        amount = development.get("mentioned_amount")
        if amount is None:
            return 0

        unit = development.get("mentioned_amount_unit")
        amount_in_lakh = amount * self.UNIT_TO_LAKH.get(unit, self.UNIT_TO_LAKH[None])

        if amount_in_lakh >= 2000:   # >= 20 crore
            return 25
        if amount_in_lakh >= 500:    # >= 5 crore
            return 20
        if amount_in_lakh >= 50:     # >= 50 lakh
            return 15
        return 10

    def _recency_bonus(self, detected_date) -> int:
        if not detected_date:
            return 0

        if isinstance(detected_date, str):
            detected_date = date.fromisoformat(detected_date)

        days_ago = (date.today() - detected_date).days

        applicable = [bonus for threshold, bonus in self.RECENCY_BONUSES.items() if days_ago <= threshold]
        return max(applicable, default=0)

    def score_all(self, developments: list[dict]) -> list[dict]:
        for development in developments:
            development["relevance_score"] = self.score(development)
        return developments

    def update_scores_in_db(self, competitor_id: str | None = None) -> int:
        supabase = get_supabase()

        query = supabase.table("competitor_developments").select("*")
        if competitor_id:
            query = query.eq("competitor_id", competitor_id)
        developments = query.execute().data

        self.score_all(developments)

        for development in developments:
            supabase.table("competitor_developments").update(
                {"relevance_score": development["relevance_score"]}
            ).eq("id", development["id"]).execute()

        return len(developments)
