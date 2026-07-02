import os
import re

# Loaded lazily on first use so the server starts fast and the model
# is only downloaded/cached once per process lifetime.
_pipe = None

SCORE_MAP = {
    "sentiment": {"negative": 70, "mixed": 50, "positive": 40, "neutral": 20},
    "intensity": {"strong": 20, "moderate": 10, "mild": 0},
    "confidence": {"high": 10, "medium": 5, "low": 0}
}

ERROR_DEFAULT = {
    "relevant": False,
    "sentiment": "neutral",
    "aspect": "general",
    "intensity": "mild",
    "key_phrase": "classification unavailable",
    "confidence": "low",
    "relevance_score": 0
}


def _get_pipe():
    global _pipe
    if _pipe is None:
        from transformers import pipeline as hf_pipeline
        print("[Classifier] Loading cardiffnlp/twitter-roberta-base-sentiment-latest ...")
        _pipe = hf_pipeline(
            "text-classification",
            model="cardiffnlp/twitter-roberta-base-sentiment-latest",
            device=-1,   # CPU; model is ~500 MB, cached in ~/.cache/huggingface
            top_k=None   # return scores for all labels
        )
        print("[Classifier] Model ready.")
    return _pipe


FINANCE_TERMS = {
    "mutual fund", "mfd", " ifa", "ifa,", "ifa.", "sip", "amfi", "amc",
    "lamf", "distributor", "advisor", "adviser", "fintech",
    "sebi", "aum", "kyc", "nfo", "folio", "redemption",
    "asset management", "demat", "broking",
    "app review", "play store", "app store",
}

# Signals that definitively mean this is not an MFD/fintech product mention
JUNK_SIGNALS = [
    # Employee profiles / job content
    "software engineer", "sales manager", "vp product", "technical lead",
    "building investwell", "interview experience", "placed in ",
    "sr. sales", "product management @", "training | investor portal",
    "complete walkthrough", "working at ", "jobs at ", "careers at ",
    # Wrong entity matches
    "fdi gap", "investwell llc", "investwell wealth management",
    "investwell platform to bridge", "concept investwell",
    # REDARC / camper / off-road electronics (collides with "RedVision")
    "redarc", "longreach le", "tvms", "camper", "caravan",
    "4x4", "offroad", "off-road", "overlanding", "rv trailer",
    "12v battery", "lithium battery", "solar panel", "fuel gauge",
    "fridge", "inverter", "wire gauge",
    # App Store / Play Store sidebar cross-listings
    "you might also like", "customers also bought", "customers also viewed",
    "see-all=customers", "more by this developer",
    # Twitter/X profile listing pages (not actual posts)
    "/ posts / x - twitter", "/ posts / twitter", "results on x | live posts",
    "posts / x |", "twitter.com/i/", "on x: \"",
    # Wrong RedVision — CCTV / security camera company (UK)
    "cctv", "nvr footage", "nvr", "ip camera", "security camera",
    "web browser footage", "redvision rogue", "rogue camera",
    "ptz camera", "hikvision", "dahua",
    # Wrong RedVision — trailer/display product
    "trailer", "7-pin", "redvision display", "tank level",
    "radiomirchi", "radio mirchi", "wildcatleadership",
    # Generic noise on all entities
    "école", "school resource officer", "alrar", "ekhigarcia",
]

# Entity-specific: Investwell must also show India/MFD context to avoid
# matching the US InvestWell LLC and African InvestWell FDI platform.
INVESTWELL_CONTEXT = {
    "india", "indian", "mfd", " ifa", "distributor", "sebi", "amfi",
    "investwellonline", "mint by investwell", "investwell mint",
    "mutual fund distributor",
}


def _is_relevant(text: str, mention: dict) -> bool:
    from backend.sa.entities import ENTITIES
    entity_name = mention.get("entity", "")
    entity_cfg = next((e for e in ENTITIES if e["name"] == entity_name), None)
    if entity_cfg is None:
        return True

    # First-party content is on the company's own site — always relevant
    if mention.get("is_first_party"):
        return True

    haystack = text.lower()

    if any(sig in haystack for sig in JUNK_SIGNALS):
        return False

    aliases = [a.lower() for a in entity_cfg.get("aliases", [])]
    name_checks = [entity_name.lower()] + aliases
    if not any(kw in haystack for kw in name_checks):
        return False

    # News articles and first-party site results skip the finance-terms gate
    if mention.get("content_type") != "news":
        if not any(term in haystack for term in FINANCE_TERMS):
            return False

    if entity_name == "Investwell":
        if not any(kw in haystack for kw in INVESTWELL_CONTEXT):
            return False

    return True


class GeminiClassifier:
    """
    Drop-in replacement for the old Groq-based classifier.
    Sentiment is now classified locally with RoBERTa — no rate limits,
    no API key required for classification.
    Groq is still used only for the weekly narrative (7 calls/week max).
    """

    def __init__(self):
        self.stats = {
            "successful": 0,
            "fallback_default": 0,
            "other_errors": 0,
            # kept so existing callers of diagnostics() don't break
            "rate_limited": 0,
            "json_errors": 0,
        }

    def classify(self, mention: dict) -> dict:
        # App store reviews carry a star rating → use it directly, skip RoBERTa
        if "_pre_classified" in mention:
            self.stats["successful"] += 1
            return mention["_pre_classified"]

        text = mention.get("raw_text", "")[:514]  # RoBERTa cap ~512 tokens
        if not text.strip():
            self.stats["fallback_default"] += 1
            return dict(ERROR_DEFAULT)

        try:
            pipe = _get_pipe()
            raw_results = pipe(text)[0]  # list of {label, score}
            scores = {r["label"].lower(): r["score"] for r in raw_results}

            top_label = max(scores, key=scores.get)
            top_score = scores[top_label]

            # Treat as "mixed" when top two labels are close and neither dominates
            sorted_scores = sorted(scores.values(), reverse=True)
            if (len(sorted_scores) >= 2
                    and top_score < 0.60
                    and (sorted_scores[0] - sorted_scores[1]) < 0.20):
                sentiment = "mixed"
            else:
                sentiment = top_label

            intensity = ("strong" if top_score > 0.80
                         else "moderate" if top_score > 0.60
                         else "mild")
            confidence = ("high" if top_score > 0.80
                          else "medium" if top_score > 0.60
                          else "low")

            relevant = _is_relevant(text, mention)

            result = {
                "relevant": relevant,
                "sentiment": sentiment,
                "aspect": "general",
                "intensity": intensity,
                "key_phrase": "",
                "confidence": confidence,
            }
            result["relevance_score"] = self._score(result)
            self.stats["successful"] += 1
            return result

        except Exception as e:
            self.stats["other_errors"] += 1
            self.stats["fallback_default"] += 1
            print(f"[Classifier] Error: {e}")
            return dict(ERROR_DEFAULT)

    def classify_batch(self, mentions: list[dict],
                       delay: float = 0.0) -> list[tuple]:
        """
        Classifies all mentions with RoBERTa.
        `delay` param kept for API compatibility with runner.py but is unused —
        local inference needs no rate-limit pacing.
        """
        results = []
        total = len(mentions)
        for i, mention in enumerate(mentions):
            print(f"[Classifier] {i + 1}/{total} [{mention.get('entity')}]: "
                  f"{mention.get('title', '')[:50]}")
            results.append((mention, self.classify(mention)))
        return results

    def _score(self, c: dict) -> int:
        base = SCORE_MAP["sentiment"].get(c.get("sentiment", "neutral"), 20)
        intensity = SCORE_MAP["intensity"].get(c.get("intensity", "mild"), 0)
        confidence = SCORE_MAP["confidence"].get(c.get("confidence", "low"), 0)
        return min(base + intensity + confidence, 100)

    def diagnostics(self) -> dict:
        return {**self.stats, "keys_configured": 0}
