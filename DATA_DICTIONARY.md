# Data Dictionary

Every number, score, and color shown anywhere in the app, traced to its exact Supabase table/column and (where computed) the formula. No LLM ever generates a number — every figure on screen is either a direct DB read or a deterministic calculation over DB fields. Last verified: 2026-07-06.

**Sidebar routes as of this update:** `/dashboard`, `/clients/health-map`, `/calendar`, `/competitive-intelligence`, `/daily-mentions`, `/team`, `/settings`. `/competitors` (old Day 17-19 page) is no longer linked — merged into `/competitive-intelligence` on 2026-07-04 — the file is still on disk but orphaned, don't treat it as live.

---

## `/dashboard` — Today's Alerts

| Shown | Supabase source | Formula |
|---|---|---|
| Alert list (type, content, badge) | `alert_records.{type, content, compliance_badge, priority, purpose, requires_customisation}` | none — direct read |
| Trigger-metric chips (e.g. "Days since login: 23") | `alert_records.trigger_metrics` (JSONB) | none — the exact prompt vars used to generate the alert, persisted verbatim (migration 018) |
| MFD name on card | `mfd_accounts.mfd_name` joined on `alert_records.mfd_account_id` | none |
| "Showing 20 of N pending alerts" | count of `alert_records` where `status='pending_approval'` | client-side selection: 1 alert per distinct `type` first (so every kind is represented), then fill remaining slots up to 20 by `priority` ascending |
| Weekly Intelligence widget | `platform_digest_records.{top_queries, query_count, mfd_count, adoption_shifts, ai_summary, raw_data}` | see Platform Intelligence Digest below |

---

## `/clients/health-map` — MFD Health Map

| Shown | Supabase source | Formula |
|---|---|---|
| Engagement score (0-100) | `mfd_accounts.{last_login_at, subscription_status, subscription_renewal_date}` + `usage_records.{login_count_7d, transaction_count_7d, ai_usage_count_7d, nft_usage_count_7d, has_used_ai_assistant, has_used_nft_feature}` | **Not stored — computed live** on every request in `backend/analytics/engagement_score.py`. See formula below. |
| Tile color | the score above | ≥70 → green, 40-69 → amber, <40 → red |

### Engagement score formula

```
engagement_subscore = login_recency + login_frequency + transaction_activity + feature_adoption
score = clamp(engagement_subscore − payment_penalty, 0, 100)
```

- **Login recency** (0-30), from `last_login_at`: <7 days = 30, 7-13 = 20, 14-27 = 10, ≥28 or never = 0
- **Login frequency** (0-20), from `login_count_7d`: ≥5 = 20, 2-4 = 12, 1 = 5, 0 = 0
- **Transaction activity** (0-25), from `transaction_count_7d`: ≥3 = 25, 1-2 = 15, 0 = 0
- **Feature adoption** (0-25): AI component — `ai_usage_count_7d`≥1 → 13, else `has_used_ai_assistant`→6, else 0. NFT component — `nft_usage_count_7d`≥1 → 12, else `has_used_nft_feature`→6, else 0.
- **Payment penalty** (subtracted): `subscription_status == "payment_failed"` → −50. Renewal due within 7 days (not yet failed) → −15. Otherwise 0.

Payment risk is kept as a heavy penalty rather than a small additive slice deliberately — several real payment-failed accounts have strong login/transaction/AI activity, so a small weight would let them score green despite an active billing problem.

---

## `/clients/[id]` — MFD Profile

| Shown | Supabase source | Formula |
|---|---|---|
| Usage summary, feature flags | `usage_records.*` | none — direct read |
| Engagement score / health status | same as Health Map | same formula as above |
| Next-action recommendation | `mfd_accounts.{subscription_status, subscription_tier}` + `usage_records.*` + computed score | Rule cascade in `recommend_next_action()`: `payment_failed` → urgent payment call; score < 40 → high-risk check-in; trial tier + `login_count_7d` ≥ 5 → upsell opportunity; `has_used_ai_assistant` false → suggest AI Assistant; `has_used_nft_feature` false → suggest NFT feature; else → healthy, no action |
| Alert history + trigger numbers | `alert_records.{type, status, created_at, trigger_metrics}` for this `mfd_account_id` | none |

---

## `/calendar` — Brand Content Queue / Scheduled Outreach / Intelligence

| Shown | Supabase source | Formula |
|---|---|---|
| Follow-prompt / similar-content cards | `alert_records` where `type IN ('follow_prompt','similar_content')`, `metadata.{target_platform, post_theme}` | none |
| Lifecycle cards + metric line | `alert_records.trigger_metrics` for onboarding/renewal/reengagement types | none — same prompt vars used to generate the message, persisted (migration 018) |
| Intelligence tab | `platform_digest_records.*` | see Platform Intelligence Digest below |

**Known current-state gap (found 2026-07-06, not a bug from this session):** the Brand Content Queue will show as effectively empty right now — all 7 rows in `company_posts` already have `is_processed = true`, and `daily_engagement_scan`'s brand-amplification step (`CompanyPostFeed.get_unprocessed()`) only generates `follow_prompt`/`similar_content` drafts for *unprocessed* posts. The only surviving rows are 4 historical `follow_prompt` alerts with `status='dispatched'` — real history, correctly untouched by today's cleanup. To repopulate this section, a new `company_posts` row needs to be added (or an existing one's `is_processed` reset to `false`), which will fan out one draft per MFD account per platform — expect a large batch of LLM calls (Day 15 precedent: 45 drafts from one post), not something to do casually.

---

## `/competitive-intelligence` — Mentions Sentiment (SA module)

**Correction from an earlier draft of this doc:** the page was rewritten in an uncommitted 2026-07-04/05 redesign, and in that rewrite the Days 17-19 mock Competitor Watch display (Recent Developments feed, relevance scoring, Weekly Digest) was **dropped from the UI entirely** — it is not a sub-tab here or anywhere else. Verified by grepping the live page file for `competitor_developments`/`getAllDevelopments`/`getLatestDigest`: zero matches. Don't assume it's still shown just because the backend still works.

Current tabs (`Overview`, `What's New`, `Compare`, `Mentions Feed`, `Trends`) are entirely backed by the separate **SA Competitive Intelligence module** — its own `sc_*`-prefixed tables, populated by real external collectors (NewsAPI/Serper/RSS/app-review scraping under `backend/sa/collectors/`), not the synthetic MFD-platform seed. See the SA module section below.

### What happened to the Days 17-19 mock Competitor Watch data

`competitor_records` / `competitor_developments` / `digest_records` and their backend logic (`backend/competitor/relevance_scorer.py`, `digest_generator.py`, `backend/routers/competitors.py`) are all still fully functional — reachable via their API endpoints — but **no page currently renders them**. The only surviving UI is on `/settings` (Watchlist section: list/add/remove competitors, still live — see `/settings` below).

This matters for today's reanchor work: as part of fixing stale seed dates (2026-07-06 session), `competitor_developments.detected_date` was shifted forward and `relevance_score` was recomputed via `RelevanceScorer.update_scores_in_db()`, and a fresh `digest_records` row was generated. That data is now correct, but currently has no UI consumer to display it in — flagging so it isn't mistaken for a rendering bug if you go looking for it on screen.

| Shown | Supabase source | Formula |
|---|---|---|
| Watchlist section (on `/settings`, not here) | `competitor_records.{competitor_name, category, tracked_channels, last_known_feature_set, price_min, price_max, pricing_model, pricing_period, pricing_notes}` | price-range badge formatted from `price_min`/`price_max`/`pricing_period` (migration 019) |
| *(orphaned, no UI)* Development relevance score | `competitor_developments.*` | see formula below — kept for when/if this gets a page again |

### Relevance score formula

```
score = clamp(TYPE_SCORE + SIGNAL_BONUS + AMOUNT_BONUS + RECENCY_BONUS, 0, 100)
```

**TYPE_SCORE** (from `development_type`):

| Type | Score |
|---|---|
| funding | 60 |
| partnership | 50 |
| leadership_change | 40 |
| pricing_change | 35 |
| feature_launch | 25 |
| other | 10 |

(Lowered from an earlier 90/75/60/55/40/20 — at those values, any "funding" row hit the 100-point ceiling as soon as any bonus applied, masking the real difference between e.g. a ₹15 crore raise and a ₹40 crore raise.)

**SIGNAL_BONUS** (topic keywords in `summary` text — only the highest matching phrase counts, not a sum):

| Phrase | Bonus |
|---|---|
| acquisition / acquired / merger | 20 |
| sebi / amfi / regulatory | 15 |
| integration / partnership / ai / machine learning | 10 |
| launched / new feature | 5 |

Note: funding-magnitude phrases ("crore", "raised", "series a/b") were deliberately removed from this list — they used to award a bonus just for the *word* appearing, regardless of the actual figure. Magnitude is now read from real data via AMOUNT_BONUS instead.

**AMOUNT_BONUS** (from `mentioned_amount` + `mentioned_amount_unit`, only applied if present — converted to a common lakh-rupee scale: 1 crore = 100 lakh):

| Amount (lakh-equivalent) | Bonus |
|---|---|
| ≥ 2000 (≥ ₹20 crore) | 25 |
| ≥ 500 (≥ ₹5 crore) | 20 |
| ≥ 50 (≥ ₹50 lakh) | 15 |
| any smaller amount present | 10 |
| no amount data | 0 |

**RECENCY_BONUS** (from `detected_date`, highest applicable):

| Days since detected | Bonus |
|---|---|
| ≤ 7 | 20 |
| ≤ 14 | 10 |
| ≤ 30 | 5 |
| > 30 | 0 |

**Tier pill**: score ≥ 70 → 🔴 High, 40-69 → 🟡 Medium, < 40 → ⚪ Low.

**Known limitation** (by design, not a bug): two `pricing_change` rows at ₹1,200/mo and ₹8,000/mo score identically — both fall in the smallest AMOUNT_BONUS tier since they're trivial relative to crore-scale fundraises. The formula correctly treats them as similarly low-relevance, just not separately ranked from each other.

---

## Platform Intelligence Digest (`platform_digest_records`, surfaced on Dashboard + Calendar)

| Field | Source | Formula |
|---|---|---|
| `top_queries`, `query_count` | `usage_records.top_ai_search_queries` (TEXT[]) across every MFD under one RM | flatten all arrays, count frequency, take top 5 by count |
| `mfd_count` | `mfd_accounts` count where `rm_id` matches | none |
| `adoption_shifts` | `usage_records.{has_used_ai_assistant, has_used_nft_feature}` vs the prior week's `usage_records.{ai_assistant_adoption_snapshot, nft_adoption_snapshot}` | any account that flipped false→true since last snapshot is "newly adopted"; snapshots overwritten with current flags at the end of each weekly run |
| `ai_summary` | written by LLM, but only from the real numbers above (rules: never invent search terms/figures, max 4 sentences) | none — text only, no numbers originate here |

---

## `/team` — Team Lead Dashboard (Days 21-22)

| Shown | Supabase source | Formula |
|---|---|---|
| RM cards, sorted worst-response-first | `rm_responsiveness_stats.{total_alerts_received, total_alerts_actioned, total_alerts_rejected, total_alerts_pending, avg_time_to_action_minutes, response_rate_pct}`, recomputed on every page load from live `alert_records` | see `RMResponsivenessTracker.compute_for_rm()` below |
| Response-rate badge color | `response_rate_pct` | ≥80 → green, 60-79 → amber, <60 → red |
| MFD health-map dots per RM | same `mfd_accounts`/`usage_records` engagement score as Health Map, grouped client-side by `rm_id` | same formula as Health Map above |
| Competitor digest top-5 | *(currently broken — see note)* `digest_records.content.top_developments` | reads the same orphaned competitor digest described in the Competitive Intelligence section above; if that table has no fresh row, this panel will look stale/empty even though everything else on the page is current |
| Follow-conversion stats + by-platform table + recent chips | `follow_prompt_conversions.{platform, converted, converted_at, days_to_convert}` | `get_conversion_stats()` / `get_recent_conversions()` in `backend/analytics/follow_conversion.py` |

### RM Responsiveness formula (`backend/analytics/responsiveness.py`)

For each RM, pulled fresh from `alert_records.{status, created_at, approved_at}` where `rm_id` matches, then upserted into `rm_responsiveness_stats` (on conflict `rm_id`):

- `total_alerts_received` = count of all alerts ever assigned to this RM
- `total_alerts_actioned` = count where `status = 'dispatched'`
- `total_alerts_rejected` = count where `status = 'rejected'`
- `total_alerts_pending` = count where `status = 'pending_approval'`
- `avg_time_to_action_minutes` = average of `(approved_at − created_at)` in minutes, over actioned alerts only
- `response_rate_pct` = `(actioned + rejected) / total_received × 100`

**Deliberate scope cut** (still true as of this update): no per-RM alert-*outcome*-success-rate exists on this page — there's no real join between `alert_outcomes` and `rm_id` in the schema, and fabricating one would break the "every number traces to a real column" rule. Global outcome stats exist at `GET /api/analytics/outcomes` if this gets built later.

---

## SA Competitive Intelligence module (`/competitive-intelligence`, `/daily-mentions`)

Added 2026-07-03, entirely separate subsystem from the rest of this doc — its own `sc_`-prefixed Supabase tables (`sc_raw_mentions`, `sc_sentiment_records`, `sc_weekly_summaries`, `sc_collection_runs`), populated by real external collectors under `backend/sa/collectors/` (NewsAPI, Serper, RSS, app-review scraping), not the synthetic MFD-platform seed. This is why the 2026-07-06 date-reanchoring session (see change log) explicitly left this module untouched — staleness there is a live-collection-cadence question, not a stale-seed-date question, and reanchoring dates here would falsify real collected timestamps.

| Page | Shown | Supabase source (via `backend/sa/routers/`) |
|---|---|---|
| `/competitive-intelligence` — Overview/Compare/Trends tabs | sentiment breakdown (positive/negative/neutral/mixed %) | `sc_sentiment_records`, classified by `backend/sa/pipeline/classifier.py` |
| `/competitive-intelligence` — Mentions Feed tab | individual mention cards, date-filterable | `sc_raw_mentions` joined to `sc_sentiment_records` |
| `/competitive-intelligence` — What's New tab | `sc_weekly_summaries` digest content | generated by `backend/sa/pipeline/runner.py Runner.recompute_all_summaries()` |
| `/daily-mentions` | day-by-day mention list | `sc_sentiment_records`/`sc_raw_mentions` filtered to a single day |

Not independently re-verified column-by-column in this update — flagged here so a future session knows this module exists and where to look, not audited to the same formula-level detail as the rest of this doc yet.

---

## `/settings`

| Shown | Supabase source |
|---|---|
| Dormancy/threshold inputs | `settings.{dormancy_threshold_days, transaction_dormancy_threshold_days, feature_adoption_gap_days, payment_risk_enabled, auto_approve_locked}` — the literal thresholds `EngagementScanner` reads to decide when an alert fires |
| Competitor Watchlist section | `competitor_records.*` — as of 2026-07-04/05, this is the **only** surviving UI for this table; the old `/competitors` page it used to share this data with is gone |

---

## Alert trigger formulas (what causes an alert to fire at all)

Computed in `backend/alerts/engagement_scanner.py`, thresholds configurable via `settings` table:

| Trigger | Rule | Priority |
|---|---|---|
| `PAYMENT_RISK` | `subscription_status == 'payment_failed'` OR renewal within 0-7 days | 1 |
| `LOGIN_DORMANT_28` | ≥28 days since `last_login_at` | 1 |
| `TRANSACTION_DORMANT_30` | ≥30 days since last transaction (only if still logging in) | 1 |
| `USING_NOT_PAYING` | trial tier + `login_count_7d` ≥ 5 + `ai_usage_count_7d` ≥ 5 | 2 |
| `LOGIN_DORMANT_14` | ≥14 days since last login | 2 |
| `TRANSACTION_DORMANT_14` | ≥14 days since last transaction | 2 |
| `LOGIN_DORMANT_7` | ≥7 days since last login | 3 |
| `FEATURE_ADOPTION_GAP` | onboarded ≥30 days ago, feature never used (one event per missing feature) | 3 |

Precedence: only the highest dormancy tier fires per account; login dormancy always pre-empts transaction dormancy for the same account.

Duplicate guard (added this session): before queuing any of the above, the scheduler checks for an existing `pending_approval` row with the same `(mfd_account_id, type)` and skips if found — previously only `reengagement_*` types had this guard, so every scheduler run re-queued duplicates for the rest.

---

## Pages with no real data (flagged, not built)

- `/analytics` — static placeholder, never built (file still on disk, not in sidebar)
- `/campaigns` — static placeholder, never built (file still on disk, not in sidebar)
- `/clients` — **removed 2026-06-22**: called a deleted V1 endpoint (404), fully superseded by Health Map + MFD Profile
- `/competitors` — **orphaned 2026-07-04/05**: file still on disk, removed from sidebar, superseded by `/competitive-intelligence`. Unlike `/clients`, its underlying tables (`competitor_records`/`competitor_developments`) aren't dead — they're just not rendered anywhere except the Watchlist section of `/settings` now (see above).

---

## Change log (2026-07-06 session — date reanchoring)

The seed data (`mfd_accounts`, `usage_records`, `competitor_developments`) was created 2026-06-17 to 06-24 and never moved forward with real time, so every dormancy/renewal/recency calculation had drifted 12-19 days stale by 2026-07-06. Fixed via a new reusable script, `scripts/reanchor_demo_data.py`:

1. **Re-ran `scripts/seed_v2.py`** — it already computes every date relative to `datetime.now()`/`date.today()` with a fixed `random.seed(42)`, so re-running it reproduces the exact same distribution (10 dormant-14, 5 dormant-28, 5 payment-risk, 5 trial, 25 healthy, +7 transaction-dormancy top-ups), just recomputed relative to today. `follow_status` reseeded to its original pattern in the same run.
2. **Shifted `competitor_developments.detected_date`** for all 27 rows via direct `UPDATE ... WHERE summary = ...`, reusing the `(summary, days_ago)` pairs already in `scripts/seed_competitors.py`'s `COMPETITORS` list (that script only inserts, never updates existing rows, so re-running it alone wouldn't have fixed this).
3. **Cleared stale derived/analytics rows** computed against the pre-reanchor account state: all of `alert_outcomes`, `follow_prompt_conversions`, `digest_records`, `platform_digest_records`, plus `alert_records` with `status IN (pending_approval, rejected)` that weren't referenced by `rm_action_log` (the 10 FK-locked `audit_load_test` rows from Day 5/20 were left untouched, same as before).
4. **Regenerated fresh alerts** by calling `POST /api/jobs/run/daily_engagement_scan` and `.../weekly_intelligence_digest` — the latter internally calls `RelevanceScorer.update_scores_in_db()`, rescoring all 27 competitor developments against their new dates.
5. **Found and fixed a duplicate-alert regression**: the `daily_engagement_scan` request kept running server-side after its HTTP client timed out, and a separate capped/manual run was made on top of it for rate-limit safety — the two runs overlapped, producing 32 `(mfd_account_id, type)` duplicate pairs. Deduped by keeping the newest row per pair (same convention as the Day 20 audit).
6. **Trimmed the regenerated queue** from 154 to 61 `alert_records` (48 pending + 13 untouched genuine `dispatched` history) — capped at 3 fresh rows per `type` so every trigger type stays represented without one type (`feature_adoption_gap`, which fired for 35/51 accounts pre-trim — a pre-existing broad-threshold issue, not introduced by this session) dominating the queue.
7. **Explicitly left untouched**: `rm_action_log` (DB-enforced append-only audit trail, genuine dispatch history — not synthetic seed data) and the SA Competitive Intelligence module (`sc_*` tables — real external collector data, not a staleness problem of this kind).
8. **Doc audit side-finding**: while updating this file, confirmed the Days 17-19 Competitor Watch display (relevance-scored feed + weekly digest) no longer has a UI home after the 2026-07-04/05 `/competitive-intelligence` redesign — see that section above. Also added the previously-undocumented `/team` page (Days 21-22) and the SA module to this dictionary for the first time.

---

## Change log (2026-06-22 session)

1. **Alerts**: added `alert_records.trigger_metrics` (migration 018) — every alert now persists the real numbers that triggered it, previously discarded after the LLM call.
2. **Duplicates**: added a dedup guard for `PAYMENT_RISK`/`TRANSACTION_DORMANT_*`/`FEATURE_ADOPTION_GAP`/`USING_NOT_PAYING` (only `reengagement_*` had one before); cleaned 586 duplicate pending rows; dashboard now caps at 20 alerts (one per kind, then by priority).
3. **Health Map score**: rewired to use `login_count_7d`, `transaction_count_7d`, `ai_usage_count_7d`, `nft_usage_count_7d` — previously driven almost entirely by `last_login_at` + payment status alone, with a dead `last_transaction_date`-based component (only 7/51 accounts had that field set).
4. **Competitor funding/pricing**: added structured columns `mentioned_amount`/`mentioned_amount_unit`/`funding_round`/`pricing_period` on `competitor_developments` and `price_min`/`price_max`/`pricing_model`/`pricing_period` on `competitor_records` (migration 019) — figures like "₹40 crore" previously existed only inside free-text `summary`/`pricing_notes`. Relevance scorer rebalanced so real magnitude is visible instead of clipped at the 100-point ceiling.
5. Manual-entry forms (Add Development, Add Competitor) updated to capture these structured numbers going forward.
6. Removed the dead `/clients` page and its nav link.

