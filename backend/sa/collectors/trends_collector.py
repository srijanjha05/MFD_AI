from datetime import date, datetime, timezone

from backend.sa.db.client import get_supabase
from backend.sa.entities import ENTITY_NAMES


class TrendsCollector:
    """
    Google Trends search-interest collector (free, no API key) via pytrends.

    Not a "mention" source — a Trends score isn't text that can be
    sentiment-classified, so this writes straight into sc_trends_scores
    rather than flowing through Deduplicator/GeminiClassifier like the
    other collectors.
    """

    def __init__(self):
        self.stats = {"entities_stored": 0, "errors": 0}

    def diagnostics(self) -> dict:
        return self.stats

    def collect_and_store(self) -> dict:
        supabase = get_supabase()

        try:
            from pytrends.request import TrendReq
        except ImportError:
            print("[Trends] pytrends not installed, skipping")
            return self.stats

        try:
            # pytrends hard-limits Google Trends payloads to 5 keywords per
            # request. ENTITY_NAMES currently has 4 entries; guard against
            # future growth past the limit rather than silently dropping one.
            kw_list = ENTITY_NAMES[:5]

            pytrends = TrendReq(hl="en-IN", tz=330)
            pytrends.build_payload(kw_list, timeframe="today 3-m", geo="IN")

            interest_df = pytrends.interest_over_time()
            if interest_df is None or interest_df.empty:
                print("[Trends] No interest_over_time data returned")
                return self.stats

            region_df = None
            try:
                region_df = pytrends.interest_by_region(
                    resolution="REGION", inc_low_vol=True
                )
            except Exception as e:
                print(f"[Trends] interest_by_region failed (non-fatal): {e}")

            today = date.today()
            latest_row = interest_df.iloc[-1]
            collected_at = datetime.now(timezone.utc).isoformat()

            for entity_name in kw_list:
                if entity_name not in interest_df.columns:
                    continue

                score = int(latest_row[entity_name])

                region_breakdown = []
                if region_df is not None and entity_name in region_df.columns:
                    top_regions = (
                        region_df[entity_name]
                        .sort_values(ascending=False)
                        .head(5)
                    )
                    region_breakdown = [
                        {"region": region, "score": int(val)}
                        for region, val in top_regions.items() if val > 0
                    ]

                try:
                    supabase.table("sc_trends_scores").upsert({
                        "entity": entity_name,
                        "period": today.isoformat(),
                        "interest_score": score,
                        "region_breakdown": region_breakdown,
                        "collected_at": collected_at,
                    }, on_conflict="entity,period").execute()
                    self.stats["entities_stored"] += 1
                except Exception as e:
                    self.stats["errors"] += 1
                    print(f"[Trends] Store error for {entity_name}: {e}")

            print(f"[Trends] Stored scores for "
                  f"{self.stats['entities_stored']} entities")

        except Exception as e:
            print(f"[Trends] Error: {e}")
            self.stats["errors"] += 1

        return self.stats
