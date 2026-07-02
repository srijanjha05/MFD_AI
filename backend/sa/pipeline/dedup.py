from backend.sa.db.client import get_supabase
import re

NOISE_SIGNALS = [
    "hiring", "apply now", "job opening", "vacancy",
    "we are looking for", "join our team", "careers at",
    "job description", "full time position",
    "software engineer", "sales manager", "vp product",
    "technical lead", "interview experience", "placed in",
    "fdi gap", "investwell llc", "concept investwell",
    "investwell wealth management",
    "redarc", "longreach le", "tvms", "camper", "caravan",
    "4x4", "offroad", "overlanding", "12v battery", "lithium battery",
    "solar panel", "fuel gauge", "inverter", "wire gauge",
    "you might also like", "customers also bought", "customers also viewed",
    # Twitter/X profile pages
    "/ posts / x - twitter", "/ posts / twitter", "results on x | live posts",
    # Wrong RedVision — CCTV / security
    "cctv", "nvr footage", " nvr ", "ip camera", "security camera",
    "ptz camera", "redvision rogue", "rogue camera", "hikvision", "dahua",
    # Wrong RedVision — trailer/display
    "7-pin", "redvision display", "tank level", "radiomirchi", "radio mirchi",
    # Generic noise
    "wildcatleadership", "school resource officer",
]


class Deduplicator:

    def __init__(self):
        self.stats = {
            "input": 0,
            "existing_url": 0,
            "short_text": 0,
            "noise": 0,
            "duplicate_text": 0,
            "kept": 0,
        }

    def filter_new(self, mentions: list[dict]) -> list[dict]:
        if not mentions:
            return []
        self.stats = {k: 0 for k in self.stats}
        self.stats["input"] = len(mentions)

        supabase = get_supabase()
        urls = [m["source_url"] for m in mentions if m.get("source_url")]
        existing = set()

        for i in range(0, len(urls), 50):
            try:
                batch = urls[i:i + 50]
                res = supabase.table("sc_raw_mentions") \
                    .select("source_url") \
                    .in_("source_url", batch) \
                    .execute()
                for row in (res.data or []):
                    existing.add(row["source_url"])
            except Exception as e:
                print(f"[Dedup] DB check error: {e}")

        new = []
        for m in mentions:
            if not m.get("source_url") or m["source_url"] in existing:
                self.stats["existing_url"] += 1
                continue
            if len(m.get("raw_text", "").split()) < 8 and \
                    m.get("source_quality") != "high":
                self.stats["short_text"] += 1
                continue
            new.append(m)

        def is_noise(m):
            text = (m.get("raw_text", "") + " " +
                    m.get("title", "")).lower()
            return any(s in text for s in NOISE_SIGNALS)

        without_noise = []
        for m in new:
            if is_noise(m):
                self.stats["noise"] += 1
                continue
            without_noise.append(m)

        text_seen = set()
        deduped = []
        for m in without_noise:
            fingerprint = self._fingerprint(m)
            if fingerprint and fingerprint in text_seen:
                self.stats["duplicate_text"] += 1
                continue
            if fingerprint:
                text_seen.add(fingerprint)
            deduped.append(m)

        self.stats["kept"] = len(deduped)
        print(f"[Dedup] {len(mentions)} in → {len(deduped)} new after filter")
        return deduped

    def diagnostics(self) -> dict:
        return dict(self.stats)

    def _fingerprint(self, mention: dict) -> str:
        text = f"{mention.get('title', '')} {mention.get('raw_text', '')}"
        text = text.lower()
        text = re.sub(r"https?://\\S+", " ", text)
        text = re.sub(r"[^a-z0-9 ]+", " ", text)
        words = [w for w in text.split() if len(w) > 2]
        return " ".join(words[:40])
