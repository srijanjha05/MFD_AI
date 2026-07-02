"""
Fetches user reviews directly from Play Store and App Store
for each entity's known app IDs.

Play Store  — google-play-scraper (uses Google's internal API, no Selenium)
App Store   — Apple iTunes RSS API (public, no auth)

Reviews arrive with star ratings (1-5), so sentiment is derived from
the rating directly — more accurate than RoBERTa for this source.
"""
import time
import requests
from collections import defaultdict


def _rating_to_sentiment(score: int) -> tuple[str, str, str]:
    """(sentiment, intensity, confidence) from a 1-5 star rating."""
    if score <= 2:
        return "negative", ("strong" if score == 1 else "moderate"), "high"
    if score == 3:
        return "neutral", "mild", "medium"
    return "positive", ("strong" if score == 5 else "moderate"), "high"


class AppReviewsCollector:

    def __init__(self):
        self.stats = defaultdict(lambda: {"play_store": 0, "app_store": 0, "errors": 0})

    def collect_entity(self, entity: dict) -> list[dict]:
        name = entity["name"]
        app_ids = entity.get("app_ids", {})
        results = []

        for pkg_id in app_ids.get("play_store", []):
            try:
                results.extend(self._play_reviews(name, pkg_id))
                self.stats[name]["play_store"] += len(results)
            except Exception as e:
                self.stats[name]["errors"] += 1
                print(f"[AppReviews] Play Store error for {name}/{pkg_id}: {e}")

        for app_id in app_ids.get("app_store", []):
            try:
                ios = self._appstore_reviews(name, app_id)
                self.stats[name]["app_store"] += len(ios)
                results.extend(ios)
            except Exception as e:
                self.stats[name]["errors"] += 1
                print(f"[AppReviews] App Store error for {name}/{app_id}: {e}")

        print(f"[AppReviews] {name}: {len(results)} reviews")
        return results

    def collect_all(self) -> list[dict]:
        from backend.sa.entities import ENTITIES
        all_results = []
        for entity in ENTITIES:
            all_results.extend(self.collect_entity(entity))
            time.sleep(1)
        return all_results

    def diagnostics(self) -> dict:
        return dict(self.stats)

    # ------------------------------------------------------------------ #
    #  Play Store                                                          #
    # ------------------------------------------------------------------ #

    def _play_reviews(self, entity_name: str, app_id: str) -> list[dict]:
        from google_play_scraper import reviews as gp_reviews, Sort
        result, _ = gp_reviews(
            app_id,
            lang="en",
            country="in",
            sort=Sort.NEWEST,
            count=200,
        )
        out = []
        for r in result:
            content = (r.get("content") or "").strip()
            if not content or len(content.split()) < 4:
                continue
            score = r.get("score", 3)
            sentiment, intensity, confidence = _rating_to_sentiment(score)
            from backend.sa.pipeline.classifier import SCORE_MAP
            base = SCORE_MAP["sentiment"].get(sentiment, 20)
            intens = SCORE_MAP["intensity"].get(intensity, 0)
            conf = SCORE_MAP["confidence"].get(confidence, 0)
            relevance_score = min(base + intens + conf, 100)

            out.append({
                "entity": entity_name,
                "source": "app_reviews",
                "source_url": f"https://play.google.com/store/apps/details?id={app_id}#review-{r.get('reviewId','')}",
                "title": f"Play Store review — {score}★",
                "raw_text": content,
                "publication_name": "Google Play Store",
                "published_at": r.get("at").isoformat() if r.get("at") else None,
                "platform": "Android App",
                # Pre-classified from rating — skip RoBERTa
                "_pre_classified": {
                    "relevant": True,
                    "sentiment": sentiment,
                    "aspect": "general",
                    "intensity": intensity,
                    "key_phrase": "",
                    "confidence": confidence,
                    "relevance_score": relevance_score,
                },
            })
        return out

    # ------------------------------------------------------------------ #
    #  App Store (Apple iTunes RSS)                                       #
    # ------------------------------------------------------------------ #

    def _appstore_reviews(self, entity_name: str, app_id: str) -> list[dict]:
        out = []
        for page in range(1, 11):   # iTunes RSS goes up to 10 pages × 50 reviews
            url = (
                f"https://itunes.apple.com/in/rss/customerreviews/"
                f"page={page}/id={app_id}/sortby=mostrecent/json"
            )
            try:
                r = requests.get(url, timeout=12,
                                 headers={"User-Agent": "Mozilla/5.0"})
                if r.status_code == 404:
                    break
                r.raise_for_status()
                feed = r.json().get("feed", {})
                entries = feed.get("entry", [])
                if not entries:
                    break

                for entry in entries:
                    # Skip the first entry which is the app metadata, not a review
                    if "im:name" in entry and "content" not in entry:
                        continue
                    content_node = entry.get("content", {})
                    content = (content_node.get("label") or "").strip() if isinstance(content_node, dict) else ""
                    if not content or len(content.split()) < 4:
                        continue

                    rating_node = entry.get("im:rating", {})
                    try:
                        score = int(rating_node.get("label", 3) if isinstance(rating_node, dict) else 3)
                    except (ValueError, TypeError):
                        score = 3

                    title_node = entry.get("title", {})
                    title = title_node.get("label", "") if isinstance(title_node, dict) else ""
                    review_id_node = entry.get("id", {})
                    review_id = review_id_node.get("label", "") if isinstance(review_id_node, dict) else ""

                    sentiment, intensity, confidence = _rating_to_sentiment(score)
                    from backend.sa.pipeline.classifier import SCORE_MAP
                    base = SCORE_MAP["sentiment"].get(sentiment, 20)
                    intens = SCORE_MAP["intensity"].get(intensity, 0)
                    conf = SCORE_MAP["confidence"].get(confidence, 0)
                    relevance_score = min(base + intens + conf, 100)

                    out.append({
                        "entity": entity_name,
                        "source": "app_reviews",
                        "source_url": f"https://apps.apple.com/in/app/id{app_id}#review-{review_id}",
                        "title": f"App Store review — {score}★: {title}"[:120],
                        "raw_text": content,
                        "publication_name": "Apple App Store",
                        "published_at": (entry.get("updated", {}) or {}).get("label"),
                        "platform": "iOS App",
                        "_pre_classified": {
                            "relevant": True,
                            "sentiment": sentiment,
                            "aspect": "general",
                            "intensity": intensity,
                            "key_phrase": "",
                            "confidence": confidence,
                            "relevance_score": relevance_score,
                        },
                    })

                time.sleep(0.5)
                if len(entries) < 2:   # only metadata entry returned
                    break

            except Exception as e:
                print(f"[AppReviews] iTunes page {page} error for {app_id}: {e}")
                break

        return out
