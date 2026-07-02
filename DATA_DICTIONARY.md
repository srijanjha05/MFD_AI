# Data Dictionary

Every number, score, and color shown anywhere in the app, traced to its exact Supabase table/column and (where computed) the formula. No LLM ever generates a number — every figure on screen is either a direct DB read or a deterministic calculation over DB fields. Last verified: 2026-06-22.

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

---

## `/competitors` — Competitor Watch

| Shown | Supabase source | Formula |
|---|---|---|
| Development cards (Recent Developments tab) | `competitor_developments.{development_type, summary, detected_date, source_url}` joined to `competitor_records.competitor_name` | none |
| Mentioned-amount badge (e.g. "₹40 Cr · Series B") | `competitor_developments.{mentioned_amount, mentioned_amount_unit, mentioned_currency, funding_round, pricing_period}` | none — structured columns (migration 019), no longer parsed out of free text |
| Relevance score + tier pill | see formula below | see formula below |
| Weekly Digest tab | `digest_records.content` (JSONB: `top_developments`, `score_distribution`, `by_competitor`) | `score_distribution` is a real count of the relevance scores below, bucketed the same way as the tier pills |
| Watchlist tab — competitor cards | `competitor_records.{competitor_name, category, tracked_channels, last_known_feature_set, price_min, price_max, pricing_model, pricing_period, pricing_notes}` | price-range badge formatted from `price_min`/`price_max`/`pricing_period` (migration 019) |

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

## `/settings`

| Shown | Supabase source |
|---|---|
| Dormancy/threshold inputs | `settings.{dormancy_threshold_days, transaction_dormancy_threshold_days, feature_adoption_gap_days, payment_risk_enabled, auto_approve_locked}` — the literal thresholds `EngagementScanner` reads to decide when an alert fires |
| Competitor Watchlist section | same `competitor_records` columns as the Competitors page |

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

- `/analytics` — static placeholder, never built
- `/campaigns` — static placeholder, never built
- `/clients` — **removed 2026-06-22**: called a deleted V1 endpoint (404), fully superseded by Health Map + MFD Profile

---

## Change log (2026-06-22 session)

1. **Alerts**: added `alert_records.trigger_metrics` (migration 018) — every alert now persists the real numbers that triggered it, previously discarded after the LLM call.
2. **Duplicates**: added a dedup guard for `PAYMENT_RISK`/`TRANSACTION_DORMANT_*`/`FEATURE_ADOPTION_GAP`/`USING_NOT_PAYING` (only `reengagement_*` had one before); cleaned 586 duplicate pending rows; dashboard now caps at 20 alerts (one per kind, then by priority).
3. **Health Map score**: rewired to use `login_count_7d`, `transaction_count_7d`, `ai_usage_count_7d`, `nft_usage_count_7d` — previously driven almost entirely by `last_login_at` + payment status alone, with a dead `last_transaction_date`-based component (only 7/51 accounts had that field set).
4. **Competitor funding/pricing**: added structured columns `mentioned_amount`/`mentioned_amount_unit`/`funding_round`/`pricing_period` on `competitor_developments` and `price_min`/`price_max`/`pricing_model`/`pricing_period` on `competitor_records` (migration 019) — figures like "₹40 crore" previously existed only inside free-text `summary`/`pricing_notes`. Relevance scorer rebalanced so real magnitude is visible instead of clipped at the 100-point ceiling.
5. Manual-entry forms (Add Development, Add Competitor) updated to capture these structured numbers going forward.
6. Removed the dead `/clients` page and its nav link.
