"""
One-shot backfill: re-classifies all existing sc_sentiment_records with RoBERTa.
Updates: sentiment, intensity, confidence, relevance_score.
Leaves key_phrase and aspect untouched (Groq values are more useful than blanks).
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '../.env'), override=True)

from db.client import get_supabase
from pipeline.classifier import GeminiClassifier, SCORE_MAP

BATCH = 50


def reclassify(clf, row):
    text = (row.get("raw_text") or "")[:514]
    if not text.strip():
        return None

    from pipeline.classifier import _get_pipe
    pipe = _get_pipe()
    raw = pipe(text)[0]
    scores = {r["label"].lower(): r["score"] for r in raw}

    top_label = max(scores, key=scores.get)
    top_score = scores[top_label]

    sorted_scores = sorted(scores.values(), reverse=True)
    if (len(sorted_scores) >= 2
            and top_score < 0.60
            and (sorted_scores[0] - sorted_scores[1]) < 0.20):
        sentiment = "mixed"
    else:
        sentiment = top_label

    intensity = "strong" if top_score > 0.80 else "moderate" if top_score > 0.60 else "mild"
    confidence = "high" if top_score > 0.80 else "medium" if top_score > 0.60 else "low"

    base = SCORE_MAP["sentiment"].get(sentiment, 20)
    intens = SCORE_MAP["intensity"].get(intensity, 0)
    conf = SCORE_MAP["confidence"].get(confidence, 0)
    relevance_score = min(base + intens + conf, 100)

    return {
        "sentiment": sentiment,
        "intensity": intensity,
        "confidence": confidence,
        "relevance_score": relevance_score,
    }


def main():
    sb = get_supabase()
    clf = GeminiClassifier()

    print("[Backfill] Fetching all sc_sentiment_records...")
    res = sb.table("sc_sentiment_records").select("id,raw_text,entity").execute()
    rows = res.data or []
    total = len(rows)
    print(f"[Backfill] {total} rows to process")

    changed = {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0}
    errors = 0
    updates = []

    for i, row in enumerate(rows):
        result = reclassify(clf, row)
        if result is None:
            errors += 1
            continue

        updates.append({"id": row["id"], **result})
        changed[result["sentiment"]] = changed.get(result["sentiment"], 0) + 1

        if (i + 1) % 100 == 0:
            print(f"[Backfill] Classified {i + 1}/{total} ...")

    print(f"[Backfill] Classification done. Pushing {len(updates)} updates to Supabase...")

    for i in range(0, len(updates), BATCH):
        batch = updates[i:i + BATCH]
        for u in batch:
            try:
                sb.table("sc_sentiment_records").update({
                    "sentiment": u["sentiment"],
                    "intensity": u["intensity"],
                    "confidence": u["confidence"],
                    "relevance_score": u["relevance_score"],
                }).eq("id", u["id"]).execute()
            except Exception as e:
                errors += 1
                print(f"[Backfill] Update error for id={u['id']}: {e}")

        print(f"[Backfill] Saved {min(i + BATCH, len(updates))}/{len(updates)}")

    print(f"\n[Backfill] Done.")
    print(f"  Sentiment breakdown: {changed}")
    print(f"  Errors: {errors}")


if __name__ == "__main__":
    main()
