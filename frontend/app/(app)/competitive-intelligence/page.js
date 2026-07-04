"use client"

import { useEffect, useState, useCallback } from "react"
import {
  BarChart, Bar, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, LineChart, Line
} from "recharts"
import { getCompetitors, getAllDevelopments, addCompetitorDevelopment } from "@/lib/api"
import { formatMentionedAmount, formatPriceRange } from "@/lib/competitorFormat"

const SA_API = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api") + "/sa"

// ── Competitor Watch ──────────────────────────────────────────────────────────

const CW_TYPE_COLORS = {
  funding: "bg-green-100 text-green-800",
  partnership: "bg-blue-100 text-blue-800",
  leadership_change: "bg-purple-100 text-purple-800",
  pricing_change: "bg-orange-100 text-orange-800",
  feature_launch: "bg-sky-100 text-sky-800",
  other: "bg-gray-100 text-gray-700",
}

const CW_TYPE_LABELS = {
  funding: "💰 Funding",
  partnership: "🤝 Partnership",
  leadership_change: "👤 Leadership",
  pricing_change: "💲 Pricing",
  feature_launch: "🚀 Feature Launch",
  other: "📌 Other",
}

const CW_PLATFORM_ICONS = {
  linkedin: "💼",
  google_news: "📰",
  reddit: "🟠",
  newsapi: "📡",
  twitter: "🐦",
  youtube: "📺",
}

function cwRelevanceTier(score) {
  if (score >= 70) return { label: "🔴 High", className: "bg-red-100 text-red-800" }
  if (score >= 40) return { label: "🟡 Medium", className: "bg-amber-100 text-amber-800" }
  return { label: "⚪ Low", className: "bg-gray-100 text-gray-700" }
}

function cwFormatDate(value) {
  if (!value) return ""
  const d = new Date(value)
  const months = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
  return `${String(d.getDate()).padStart(2,"0")} ${months[d.getMonth()]} ${d.getFullYear()}`
}

function CwTypeBadge({ type }) {
  return (
    <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${CW_TYPE_COLORS[type] || CW_TYPE_COLORS.other}`}>
      {CW_TYPE_LABELS[type] || type}
    </span>
  )
}

function CwRelevanceBadge({ score }) {
  const tier = cwRelevanceTier(score)
  return (
    <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${tier.className}`}>
      {tier.label} ({score})
    </span>
  )
}

function CwAmountBadge({ development }) {
  const formatted = formatMentionedAmount(
    development.mentioned_amount,
    development.mentioned_amount_unit,
    development.mentioned_currency
  )
  if (!formatted) return null
  return (
    <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800">
      {formatted}
      {development.funding_round ? ` · ${development.funding_round}` : ""}
      {development.pricing_period ? `/${development.pricing_period}` : ""}
    </span>
  )
}

function CwDevelopmentCard({ development }) {
  return (
    <div className="bg-white rounded-lg border border-gray-200 p-4 space-y-2">
      <div className="flex items-start justify-between">
        <div className="space-y-1">
          <p className="font-semibold text-gray-900">{development.competitor_name}</p>
          <div className="flex items-center gap-2">
            <CwTypeBadge type={development.development_type} />
            <CwAmountBadge development={development} />
          </div>
        </div>
        <CwRelevanceBadge score={development.relevance_score} />
      </div>
      <p className="text-sm text-gray-700">{development.summary}</p>
      <div className="flex items-center justify-between text-xs text-gray-500">
        <span>{cwFormatDate(development.detected_date)}</span>
        {development.source_url && (
          <a href={development.source_url} target="_blank" rel="noopener noreferrer"
             className="text-blue-600 hover:underline">
            View source →
          </a>
        )}
      </div>
    </div>
  )
}

function CwFeedTab() {
  const [developments, setDevelopments] = useState(null)
  const [competitors, setCompetitors] = useState([])
  const [loadError, setLoadError] = useState("")
  const [competitorFilter, setCompetitorFilter] = useState("all")
  const [typeFilter, setTypeFilter] = useState("all")

  useEffect(() => {
    Promise.all([getAllDevelopments(), getCompetitors()])
      .then(([devs, comps]) => { setDevelopments(devs); setCompetitors(comps) })
      .catch(() => setLoadError("Failed to load competitor developments"))
  }, [])

  if (loadError) return <p className="text-sm text-red-600">{loadError}</p>
  if (developments === null) return <p className="text-sm text-gray-500">Loading developments...</p>

  const filtered = developments.filter(d => {
    if (competitorFilter !== "all" && d.competitor_id !== competitorFilter) return false
    if (typeFilter !== "all" && d.development_type !== typeFilter) return false
    return true
  })

  const high = filtered.filter(d => d.relevance_score >= 70).length
  const medium = filtered.filter(d => d.relevance_score >= 40 && d.relevance_score < 70).length
  const low = filtered.filter(d => d.relevance_score < 40).length

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-3">
        <select value={competitorFilter} onChange={e => setCompetitorFilter(e.target.value)}
                className="rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
          <option value="all">All Competitors</option>
          {competitors.map(c => <option key={c.id} value={c.id}>{c.competitor_name}</option>)}
        </select>
        <select value={typeFilter} onChange={e => setTypeFilter(e.target.value)}
                className="rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
          <option value="all">All Types</option>
          {Object.keys(CW_TYPE_LABELS).map(t => <option key={t} value={t}>{CW_TYPE_LABELS[t]}</option>)}
        </select>
      </div>
      <p className="text-sm text-gray-600">
        Showing {filtered.length} development{filtered.length === 1 ? "" : "s"} &nbsp;|&nbsp;
        🔴 High: {high} &nbsp;🟡 Medium: {medium} &nbsp;⚪ Low: {low}
      </p>
      <div className="space-y-3">
        {filtered.length === 0
          ? <p className="text-sm text-gray-500">No developments match the current filters.</p>
          : filtered.map(d => <CwDevelopmentCard key={d.id} development={d} />)
        }
      </div>
    </div>
  )
}

function CwAddDevelopmentForm({ competitorId, onAdded, onCancel }) {
  const [developmentType, setDevelopmentType] = useState("feature_launch")
  const [summary, setSummary] = useState("")
  const [sourceUrl, setSourceUrl] = useState("")
  const [mentionedAmount, setMentionedAmount] = useState("")
  const [mentionedAmountUnit, setMentionedAmountUnit] = useState("crore")
  const [fundingRound, setFundingRound] = useState("")
  const [pricingPeriod, setPricingPeriod] = useState("month")
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState("")

  const showAmountFields = developmentType === "funding" || developmentType === "pricing_change"

  async function handleSubmit() {
    if (!summary.trim()) return
    setSaving(true)
    setError("")
    try {
      await addCompetitorDevelopment(competitorId, {
        development_type: developmentType,
        summary: summary.trim(),
        source_url: sourceUrl.trim() || undefined,
        mentioned_amount: mentionedAmount.trim() ? Number(mentionedAmount) : undefined,
        mentioned_amount_unit: mentionedAmount.trim() && developmentType === "funding" ? mentionedAmountUnit : undefined,
        funding_round: developmentType === "funding" ? fundingRound.trim() || undefined : undefined,
        pricing_period: developmentType === "pricing_change" && mentionedAmount.trim() ? pricingPeriod : undefined,
      })
      onAdded()
    } catch {
      setError("Failed to add development")
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="border-t border-gray-100 pt-3 mt-3 space-y-2">
      <select value={developmentType} onChange={e => setDevelopmentType(e.target.value)}
              className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
        {Object.keys(CW_TYPE_LABELS).map(t => <option key={t} value={t}>{CW_TYPE_LABELS[t]}</option>)}
      </select>
      <textarea placeholder="Summary" value={summary} onChange={e => setSummary(e.target.value)} rows={2}
                className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
      {showAmountFields && (
        <div className="space-y-2 bg-gray-50 rounded-md p-2">
          <div className="flex gap-2">
            <input type="number" placeholder={developmentType === "funding" ? "Amount" : "Amount (₹)"}
                   value={mentionedAmount} onChange={e => setMentionedAmount(e.target.value)}
                   className="flex-1 rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
            {developmentType === "funding"
              ? <select value={mentionedAmountUnit} onChange={e => setMentionedAmountUnit(e.target.value)}
                        className="rounded-md border border-gray-300 px-2 py-2 text-sm">
                  <option value="crore">Crore</option>
                  <option value="lakh">Lakh</option>
                </select>
              : <select value={pricingPeriod} onChange={e => setPricingPeriod(e.target.value)}
                        className="rounded-md border border-gray-300 px-2 py-2 text-sm">
                  <option value="month">/month</option>
                  <option value="year">/year</option>
                </select>
            }
          </div>
          {developmentType === "funding" && (
            <input type="text" placeholder="Funding round (e.g. Series A)" value={fundingRound}
                   onChange={e => setFundingRound(e.target.value)}
                   className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
          )}
        </div>
      )}
      <input type="text" placeholder="Source URL (optional)" value={sourceUrl}
             onChange={e => setSourceUrl(e.target.value)}
             className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
      <div className="flex gap-2">
        <button type="button" onClick={handleSubmit} disabled={saving}
                className="rounded-md bg-blue-600 text-white px-3 py-1.5 text-sm font-medium hover:bg-blue-700 disabled:opacity-50 transition-colors">
          {saving ? "Adding..." : "Submit"}
        </button>
        <button type="button" onClick={onCancel}
                className="rounded-md bg-gray-100 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-200 transition-colors">
          Cancel
        </button>
      </div>
      {error && <p className="text-xs text-red-600">{error}</p>}
    </div>
  )
}

function CwCompetitorCard({ competitor }) {
  const [addingDev, setAddingDev] = useState(false)
  const [devAdded, setDevAdded] = useState(false)

  return (
    <div className="bg-white rounded-lg border border-gray-200 p-4 space-y-3">
      <div className="flex items-start justify-between">
        <div>
          <p className="font-semibold text-gray-900">{competitor.competitor_name}</p>
          <p className="text-sm text-gray-500">{competitor.category}</p>
        </div>
        <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-gray-100 text-gray-700">
          {competitor.development_count ?? 0} developments
        </span>
      </div>
      {competitor.last_known_feature_set && (
        <p className="text-sm text-gray-700">{competitor.last_known_feature_set}</p>
      )}
      <div className="flex flex-wrap items-center gap-2">
        {formatPriceRange(competitor.price_min, competitor.price_max, competitor.pricing_period) && (
          <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800">
            💲 {formatPriceRange(competitor.price_min, competitor.price_max, competitor.pricing_period)}
          </span>
        )}
        {competitor.pricing_model && (
          <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-gray-100 text-gray-700 capitalize">
            {competitor.pricing_model}
          </span>
        )}
      </div>
      {competitor.pricing_notes && (
        <p className="text-xs text-gray-500">{competitor.pricing_notes}</p>
      )}
      <div className="flex flex-wrap gap-2">
        {(competitor.tracked_channels || []).map((ch, i) => (
          <span key={i} className="inline-flex items-center gap-1 text-xs text-gray-600 bg-gray-50 rounded px-2 py-1">
            <span>{CW_PLATFORM_ICONS[ch.platform] || "🔗"}</span>
            <span className="truncate max-w-[200px]">{ch.url || ch.query}</span>
          </span>
        ))}
      </div>
      <div className="pt-1">
        {devAdded
          ? <span className="text-xs text-green-700">Development added ✓</span>
          : <button type="button" onClick={() => setAddingDev(v => !v)}
                    className="rounded-md bg-gray-100 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-200 transition-colors">
              {addingDev ? "Close" : "Add Development"}
            </button>
        }
      </div>
      {addingDev && (
        <CwAddDevelopmentForm competitorId={competitor.id} onCancel={() => setAddingDev(false)}
                              onAdded={() => { setAddingDev(false); setDevAdded(true) }} />
      )}
    </div>
  )
}

function CwWatchlistTab() {
  const [competitors, setCompetitors] = useState(null)
  const [loadError, setLoadError] = useState("")

  useEffect(() => {
    getCompetitors()
      .then(setCompetitors)
      .catch(() => setLoadError("Failed to load watchlist"))
  }, [])

  if (loadError) return <p className="text-sm text-red-600">{loadError}</p>
  if (competitors === null) return <p className="text-sm text-gray-500">Loading watchlist...</p>

  return (
    <div className="space-y-3">
      {competitors.map(c => <CwCompetitorCard key={c.id} competitor={c} />)}
    </div>
  )
}

function CompetitorWatchView() {
  const [subTab, setSubTab] = useState("feed")
  const subTabs = [
    { key: "feed", label: "Recent Developments" },
    { key: "watchlist", label: "Watchlist" },
  ]
  return (
    <div>
      <div style={{ display: "flex", gap: 8, marginBottom: 20, borderBottom: "1px solid #e5e7eb" }}>
        {subTabs.map(t => (
          <button key={t.key} onClick={() => setSubTab(t.key)}
                  style={{
                    padding: "8px 14px", border: "none", background: "none", cursor: "pointer",
                    fontWeight: subTab === t.key ? 700 : 400,
                    color: subTab === t.key ? "#2563eb" : "#6b7280",
                    borderBottom: subTab === t.key ? "2px solid #2563eb" : "2px solid transparent"
                  }}>
            {t.label}
          </button>
        ))}
      </div>
      {subTab === "feed" && <CwFeedTab />}
      {subTab === "watchlist" && <CwWatchlistTab />}
    </div>
  )
}

// ── SA Components ─────────────────────────────────────────────────────────────

const COLORS = {
  positive: { bg: "#dcfce7", text: "#16a34a", bar: "#16a34a" },
  negative: { bg: "#fee2e2", text: "#dc2626", bar: "#dc2626" },
  neutral:  { bg: "#f3f4f6", text: "#6b7280", bar: "#9ca3af" },
  mixed:    { bg: "#fef3c7", text: "#d97706", bar: "#d97706" },
}

const ENTITY_COLORS = {
  "Compoundexpress": "#2563eb",
  "Investwell":      "#059669",
  "RedVision":       "#0ea5e9",
}

const ENTITY_NAMES = ["Compoundexpress", "Investwell", "RedVision"]
const SENTIMENTS = ["positive", "negative", "neutral", "mixed"]

function SentimentBadge({ sentiment }) {
  const c = COLORS[sentiment] || COLORS.neutral
  return (
    <span style={{
      background: c.bg, color: c.text, padding: "2px 10px",
      borderRadius: 12, fontSize: 12, fontWeight: 600, textTransform: "capitalize"
    }}>
      {sentiment}
    </span>
  )
}

function SentimentBar({ summary }) {
  const total = summary.total_mentions || 0
  if (!total) return null
  const segs = [
    { key: "positive", pct: summary.positive_pct },
    { key: "negative", pct: summary.negative_pct },
    { key: "neutral",  pct: summary.neutral_pct  },
    { key: "mixed",    pct: summary.mixed_pct    },
  ]
  return (
    <div style={{ display: "flex", height: 10, borderRadius: 6, overflow: "hidden", width: "100%" }}>
      {segs.map(s => s.pct > 0 && (
        <div key={s.key} style={{ width: `${s.pct}%`, background: COLORS[s.key].bar }} />
      ))}
    </div>
  )
}

function dominantSentiment(summary) {
  const buckets = [
    { key: "positive", pct: summary.positive_pct || 0 },
    { key: "negative", pct: summary.negative_pct || 0 },
    { key: "neutral",  pct: summary.neutral_pct  || 0 },
    { key: "mixed",    pct: summary.mixed_pct    || 0 },
  ]
  return buckets.reduce((a, b) => (b.pct > a.pct ? b : a)).key
}

function EntityCard({ entity, hasData, summary }) {
  if (!hasData || !summary) {
    return (
      <div style={{
        background: "#fff", border: "1px solid #e5e7eb", borderRadius: 12,
        padding: 20, opacity: 0.55
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <span style={{
            width: 10, height: 10, borderRadius: "50%",
            background: ENTITY_COLORS[entity] || "#9ca3af", flexShrink: 0
          }} />
          <h3 style={{ margin: 0, color: "#374151", fontSize: 15 }}>{entity}</h3>
        </div>
        <p style={{ color: "#9ca3af", marginTop: 8, fontSize: 13 }}>No data collected yet</p>
      </div>
    )
  }

  const dom = dominantSentiment(summary)
  const borderColor = COLORS[dom]?.bar || "#9ca3af"
  const topPhrase = (summary.top_key_phrases || [])[0]?.phrase

  // Show at most 120 chars of the AI narrative
  const narrative = summary.ai_narrative
    ? (summary.ai_narrative.length > 120
        ? summary.ai_narrative.slice(0, 117) + "…"
        : summary.ai_narrative)
    : null

  return (
    <div style={{
      background: "#fff", border: `2px solid ${borderColor}`, borderRadius: 12,
      padding: 18, display: "flex", flexDirection: "column", gap: 10
    }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{
            width: 10, height: 10, borderRadius: "50%",
            background: ENTITY_COLORS[entity] || "#9ca3af", flexShrink: 0
          }} />
          <h3 style={{ margin: 0, fontSize: 15 }}>{entity}</h3>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
          <SentimentBadge sentiment={dom} />
          <div style={{ textAlign: "right" }}>
            <div style={{ fontSize: 12, color: "#374151", fontWeight: 600 }}>{summary.all_time_total ?? summary.total_mentions} mentions</div>
            <div style={{ fontSize: 11, color: "#9ca3af" }}>{summary.total_mentions} this week</div>
          </div>
        </div>
      </div>

      <SentimentBar summary={summary} />

      <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
        <span style={{ fontSize: 12, color: COLORS.positive.text, fontWeight: 600 }}>
          {summary.positive_pct}% pos
        </span>
        <span style={{ fontSize: 12, color: COLORS.negative.text, fontWeight: 600 }}>
          {summary.negative_pct}% neg
        </span>
        <span style={{ fontSize: 12, color: COLORS.neutral.text }}>
          {summary.neutral_pct}% neutral
        </span>
        <span style={{ fontSize: 12, color: COLORS.mixed.text }}>
          {summary.mixed_pct}% mixed
        </span>
      </div>

      {narrative && (
        <p style={{
          fontSize: 12, color: "#4b5563", margin: 0, lineHeight: 1.5,
          borderLeft: `3px solid ${borderColor}`, paddingLeft: 8
        }}>
          {narrative}
        </p>
      )}

      {!narrative && topPhrase && (
        <p style={{ fontSize: 12, color: "#374151", margin: 0, fontStyle: "italic" }}>
          "{topPhrase}"
        </p>
      )}
    </div>
  )
}

function OverviewView({ platform, setOverviewPlatform }) {
  const [overview, setOverview] = useState(null)
  const [platforms, setPlatforms] = useState([])

  useEffect(() => {
    fetch(`${SA_API}/sentiment/platforms`)
      .then(r => r.json())
      .then(d => setPlatforms(d.platforms || []))
      .catch(() => setPlatforms([]))
  }, [])

  const load = useCallback(() => {
    const params = platform ? `?platform=${encodeURIComponent(platform)}` : ""
    fetch(`${SA_API}/sentiment/overview${params}`)
      .then(r => r.json())
      .then(setOverview)
      .catch(() => {})
  }, [platform])

  useEffect(() => { load() }, [load])

  return (
    <div>
      <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16, flexWrap: "wrap" }}>
        <span style={{ fontSize: 13, color: "#374151", fontWeight: 600 }}>Filter by platform:</span>
        <select
          value={platform}
          onChange={e => setOverviewPlatform(e.target.value)}
          style={{ padding: "6px 12px", borderRadius: 6, border: "1px solid #d1d5db", fontSize: 13 }}
        >
          <option value="">All platforms</option>
          {platforms.map(p => <option key={p} value={p}>{p}</option>)}
        </select>
        {platform && (
          <button
            onClick={() => setOverviewPlatform("")}
            style={{ padding: "5px 10px", borderRadius: 6, border: "1px solid #d1d5db", background: "#fff", cursor: "pointer", fontSize: 12 }}
          >
            Clear
          </button>
        )}
        {platform && (
          <span style={{ fontSize: 12, color: "#6b7280", background: "#f3f4f6", padding: "4px 10px", borderRadius: 8 }}>
            Showing live stats for: <strong>{platform}</strong>
          </span>
        )}
      </div>

      {!overview && <p style={{ color: "#9ca3af" }}>Loading...</p>}
      {overview && (
        <div style={{
          display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))",
          gap: 16
        }}>
          {overview.entities.map(e => (
            <EntityCard key={e.entity} entity={e.entity} hasData={e.has_data} summary={e.summary} />
          ))}
        </div>
      )}
    </div>
  )
}

function CompareView({ compare }) {
  if (!compare) return <p>Loading...</p>
  const data = compare.comparison

  return (
    <div>
      <h3>Total Mentions (Share of Voice)</h3>
      <ResponsiveContainer width="100%" height={300}>
        <BarChart data={data} layout="vertical" margin={{ left: 20 }}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis type="number" />
          <YAxis type="category" dataKey="entity" width={130} />
          <Tooltip />
          <Bar dataKey="total_mentions" radius={[0, 4, 4, 0]}>
            {data.map((d, i) => (
              <Cell key={i} fill={ENTITY_COLORS[d.entity] || "#888"} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>

      <h3 style={{ marginTop: 32 }}>Sentiment Breakdown by Company</h3>
      <ResponsiveContainer width="100%" height={320}>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="entity" tick={{ fontSize: 11 }} />
          <YAxis />
          <Tooltip />
          <Legend />
          <Bar dataKey="positive_pct" name="Positive %" stackId="a" fill={COLORS.positive.bar} />
          <Bar dataKey="negative_pct" name="Negative %" stackId="a" fill={COLORS.negative.bar} />
          <Bar dataKey="neutral_pct"  name="Neutral %"  stackId="a" fill={COLORS.neutral.bar}  />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

function formatDate(iso) {
  if (!iso) return null
  return new Date(iso).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" })
}

function DateRangeBanner() {
  const [range, setRange] = useState(null)
  useEffect(() => {
    fetch(`${SA_API}/sentiment/date-range`).then(r => r.json()).then(setRange).catch(() => {})
  }, [])
  if (!range || (!range.earliest_collected_at && !range.latest_collected_at)) return null
  return (
    <p style={{ fontSize: 12, color: "#9ca3af", marginBottom: 16 }}>
      Data sourced from {formatDate(range.earliest_collected_at)} to {formatDate(range.latest_collected_at)}
    </p>
  )
}

function MentionCard({ m }) {
  return (
    <div style={{ background: "#fff", border: "1px solid #e5e7eb", borderRadius: 10, padding: 14 }}>
      <div style={{ display: "flex", gap: 8, alignItems: "center", marginBottom: 6, flexWrap: "wrap" }}>
        <span style={{
          background: "#eef2ff", color: ENTITY_COLORS[m.entity] || "#374151",
          padding: "2px 10px", borderRadius: 12, fontSize: 12, fontWeight: 600
        }}>
          {m.entity}
        </span>
        <SentimentBadge sentiment={m.sentiment} />
        {m.is_first_party && (
          <span title="Published by the company itself" style={{
            background: "#fef3c7", color: "#92400e",
            padding: "2px 10px", borderRadius: 12, fontSize: 11, fontWeight: 700
          }}>
            First-party
          </span>
        )}
        <span style={{ fontSize: 12, color: "#6b7280" }}>{m.intensity}</span>
        <span style={{ fontSize: 12, color: "#9ca3af" }}>· {m.source}</span>
        {m.publication_name && <span style={{ fontSize: 12, color: "#9ca3af" }}>· {m.publication_name}</span>}
        <span style={{ fontSize: 12, color: m.published_at ? "#9ca3af" : "#d97706" }}>
          · {m.published_at
            ? formatDate(m.published_at)
            : m.collected_at
              ? `${formatDate(m.collected_at)} (collected)`
              : "No date"}
        </span>
      </div>
      {m.key_phrase && (
        <p style={{ fontSize: 13, fontStyle: "italic", color: "#374151", margin: "4px 0" }}>
          "{m.key_phrase}"
        </p>
      )}
      <p style={{ fontSize: 13, color: "#6b7280", margin: "4px 0" }}>
        {(m.raw_text || "").slice(0, 220)}{(m.raw_text || "").length > 220 ? "..." : ""}
      </p>
      {m.source_url && (
        <a href={m.source_url} target="_blank" rel="noopener noreferrer"
           style={{ fontSize: 12, color: "#2563eb" }}>
          {m.source_url}
        </a>
      )}
    </div>
  )
}

function isoToday() { return new Date().toISOString().slice(0, 10) }
function isoNDaysAgo(n) { const d = new Date(); d.setDate(d.getDate() - n); return d.toISOString().slice(0, 10) }

function MentionsView() {
  const [entity, setEntity] = useState("")
  const [sentiment, setSentiment] = useState(null)
  const [platform, setPlatform] = useState("")
  const [hideDomain, setHideDomain] = useState("")
  const [hideFirstParty, setHideFirstParty] = useState(false)
  const [platforms, setPlatforms] = useState([])
  const [mentions, setMentions] = useState(null)
  const [dateFrom, setDateFrom] = useState(isoNDaysAgo(7))
  const [dateTo, setDateTo]     = useState(isoToday())
  const [dateField, setDateField] = useState("published_at")

  useEffect(() => {
    fetch(`${SA_API}/sentiment/platforms`)
      .then(r => r.json())
      .then(d => setPlatforms(d.platforms || []))
      .catch(() => setPlatforms([]))
  }, [])

  useEffect(() => {
    const params = new URLSearchParams({ limit: "700" })
    if (entity) params.set("entity", entity)
    if (sentiment) params.set("sentiment", sentiment)
    if (platform) params.set("platform", platform)
    if (hideDomain.trim()) params.set("hide_domain", hideDomain.trim())
    if (hideFirstParty) params.set("hide_first_party", "true")
    if (dateFrom) params.set("date_from", dateFrom)
    if (dateTo)   params.set("date_to",   dateTo)
    params.set("date_field", dateField)
    fetch(`${SA_API}/sentiment/mentions?${params}`)
      .then(r => r.json())
      .then(d => setMentions(d.mentions))
      .catch(() => setMentions([]))
  }, [entity, sentiment, platform, hideDomain, hideFirstParty, dateFrom, dateTo, dateField])

  const grouped = {}
  for (const m of mentions || []) {
    const key = m.platform || "Other"
    if (!grouped[key]) grouped[key] = []
    grouped[key].push(m)
  }
  const groupKeys = Object.keys(grouped).sort((a, b) => grouped[b].length - grouped[a].length)

  return (
    <div>
      <DateRangeBanner />

      {/* Date filters */}
      <div style={{
        background: "#fff", border: "1px solid #e5e7eb", borderRadius: 10,
        padding: 14, marginBottom: 16, display: "flex", flexDirection: "column", gap: 10
      }}>
        <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
          <span style={{ fontSize: 12, color: "#6b7280" }}>Filter by:</span>
          {[["published_at", "Published date"], ["collected_at", "Collection date"]].map(([val, label]) => (
            <button key={val} onClick={() => setDateField(val)} style={{
              padding: "5px 12px", borderRadius: 6, border: "1px solid #d1d5db", fontSize: 12, cursor: "pointer",
              background: dateField === val ? "#eff6ff" : "#fff",
              color: dateField === val ? "#1d4ed8" : "#374151",
              fontWeight: dateField === val ? 700 : 400,
            }}>{label}</button>
          ))}
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <span style={{ fontSize: 12, color: "#6b7280", alignSelf: "center" }}>Quick:</span>
          {[
            ["Today",     isoToday(),      isoToday()     ],
            ["Yesterday", isoNDaysAgo(1),  isoNDaysAgo(1) ],
            ["Last 7d",   isoNDaysAgo(7),  isoToday()     ],
            ["Last 30d",  isoNDaysAgo(30), isoToday()     ],
          ].map(([label, from, to]) => (
            <button key={label} onClick={() => { setDateFrom(from); setDateTo(to) }} style={{
              padding: "5px 12px", borderRadius: 6, border: "1px solid #d1d5db", fontSize: 12, cursor: "pointer",
              background: (dateFrom === from && dateTo === to) ? "#eff6ff" : "#fff",
              color: (dateFrom === from && dateTo === to) ? "#1d4ed8" : "#374151",
              fontWeight: (dateFrom === from && dateTo === to) ? 700 : 400,
            }}>{label}</button>
          ))}
        </div>
        <div style={{ display: "flex", gap: 12, alignItems: "center", flexWrap: "wrap" }}>
          <label style={{ fontSize: 13, color: "#374151", display: "flex", alignItems: "center", gap: 6 }}>
            From: <input type="date" value={dateFrom} onChange={e => setDateFrom(e.target.value)}
                         style={{ padding: "5px 8px", borderRadius: 6, border: "1px solid #d1d5db", fontSize: 13 }} />
          </label>
          <label style={{ fontSize: 13, color: "#374151", display: "flex", alignItems: "center", gap: 6 }}>
            To: <input type="date" value={dateTo} onChange={e => setDateTo(e.target.value)}
                       style={{ padding: "5px 8px", borderRadius: 6, border: "1px solid #d1d5db", fontSize: 13 }} />
          </label>
        </div>
      </div>

      {/* Existing filters */}
      <div style={{ display: "flex", gap: 12, marginBottom: 16, alignItems: "center", flexWrap: "wrap" }}>
        <select value={entity} onChange={e => setEntity(e.target.value)}
                style={{ padding: 8, borderRadius: 6, border: "1px solid #d1d5db" }}>
          <option value="">All entities</option>
          {ENTITY_NAMES.map(n => <option key={n} value={n}>{n}</option>)}
        </select>
        <select value={platform} onChange={e => setPlatform(e.target.value)}
                style={{ padding: 8, borderRadius: 6, border: "1px solid #d1d5db" }}>
          <option value="">All platforms</option>
          {platforms.map(p => <option key={p} value={p}>{p}</option>)}
        </select>
        {SENTIMENTS.map(s => (
          <button key={s} onClick={() => setSentiment(sentiment === s ? null : s)}
                  style={{
                    padding: "6px 12px", borderRadius: 6, cursor: "pointer",
                    border: sentiment === s ? `2px solid ${COLORS[s].text}` : "1px solid #d1d5db",
                    background: sentiment === s ? COLORS[s].bg : "#fff",
                    color: sentiment === s ? COLORS[s].text : "#374151",
                    textTransform: "capitalize", fontWeight: sentiment === s ? 700 : 400
                  }}>
            {s}
          </button>
        ))}
        <input type="text" value={hideDomain} onChange={e => setHideDomain(e.target.value)}
               placeholder="Hide domain (e.g. compoundexpress.com)"
               style={{ padding: 8, borderRadius: 6, border: "1px solid #d1d5db", fontSize: 13, minWidth: 220 }} />
        {hideDomain && (
          <button onClick={() => setHideDomain("")}
                  style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid #d1d5db", background: "#fff", cursor: "pointer", fontSize: 12 }}>
            Clear
          </button>
        )}
        <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 13, color: "#374151", cursor: "pointer" }}>
          <input type="checkbox" checked={hideFirstParty}
                 onChange={e => setHideFirstParty(e.target.checked)} />
          Hide first-party
        </label>
      </div>

      {mentions === null && <p>Loading...</p>}
      {mentions !== null && mentions.length === 0 && <p style={{ color: "#9ca3af" }}>No mentions found.</p>}
      {mentions !== null && mentions.length > 0 && (
        <p style={{ margin: "0 0 12px", fontSize: 13, color: "#6b7280" }}>
          Showing <strong>{mentions.length}</strong> mention{mentions.length !== 1 ? "s" : ""}
          {" · "}{dateField === "published_at" ? "published" : "collected"} {dateFrom} → {dateTo}
        </p>
      )}

      <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
        {groupKeys.map(key => (
          <div key={key}>
            <h4 style={{
              display: "flex", alignItems: "center", gap: 8, margin: "0 0 8px",
              fontSize: 13, fontWeight: 700, color: "#374151"
            }}>
              {key}
              <span style={{
                fontSize: 11, fontWeight: 600, color: "#6b7280",
                background: "#f3f4f6", padding: "1px 8px", borderRadius: 10
              }}>
                {grouped[key].length}
              </span>
            </h4>
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {grouped[key].map(m => <MentionCard key={m.id} m={m} />)}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

function TrendsView() {
  const [entity, setEntity] = useState("Compoundexpress")
  const [trend, setTrend] = useState(null)

  useEffect(() => {
    fetch(`${SA_API}/sentiment/trend?entity=${entity}&weeks=4`)
      .then(r => r.json())
      .then(setTrend)
      .catch(() => setTrend({ weeks: [] }))
  }, [entity])

  return (
    <div>
      <select value={entity} onChange={e => setEntity(e.target.value)}
              style={{ padding: 8, borderRadius: 6, border: "1px solid #d1d5db", marginBottom: 16 }}>
        {ENTITY_NAMES.map(n => <option key={n} value={n}>{n}</option>)}
      </select>

      {!trend && <p>Loading...</p>}
      {trend && trend.weeks.length === 0 && <p style={{ color: "#9ca3af" }}>No trend data yet.</p>}

      {trend && trend.weeks.length > 0 && (
        <ResponsiveContainer width="100%" height={350}>
          <LineChart data={trend.weeks}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="week_start" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey="positive_pct" name="Positive %" stroke={COLORS.positive.bar} strokeWidth={2} />
            <Line type="monotone" dataKey="negative_pct" name="Negative %" stroke={COLORS.negative.bar} strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      )}
    </div>
  )
}

function WhatsNewView() {
  const [digests, setDigests] = useState(null)
  const [selectedEntity, setSelectedEntity] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [emailStatus, setEmailStatus] = useState(null) // null | "sending" | "sent" | "error"
  const [emailTo, setEmailTo] = useState("")

  useEffect(() => {
    setLoading(true)
    setError(null)
    fetch(`${SA_API}/news/digest`)
      .then(r => r.json())
      .then(data => {
        setDigests(data.digests || [])
        setLoading(false)
      })
      .catch(e => {
        setError(e.message)
        setLoading(false)
      })
  }, [])

  function sendEmail() {
    if (!emailTo.trim()) return
    setEmailStatus("sending")
    fetch(`${SA_API}/email/send-whats-new`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ to_email: emailTo.trim() }),
    })
      .then(r => r.json())
      .then(data => {
        setEmailStatus(data.status === "sent" ? "sent" : "error")
        setTimeout(() => setEmailStatus(null), 4000)
      })
      .catch(() => {
        setEmailStatus("error")
        setTimeout(() => setEmailStatus(null), 4000)
      })
  }

  if (loading) return (
    <div style={{ padding: "40px 0", textAlign: "center", color: "#9ca3af" }}>
      <p style={{ margin: 0 }}>Generating AI articles…</p>
      <p style={{ margin: "4px 0 0", fontSize: 12 }}>This may take 10-15 seconds on first load</p>
    </div>
  )
  if (error) return <p style={{ color: "#dc2626" }}>Error: {error}</p>

  const filteredDigests = selectedEntity
    ? (digests || []).filter(d => d.entity === selectedEntity)
    : digests || []

  const totalSources = (digests || []).reduce((s, d) => s + (d.sources_count || 0), 0)

  return (
    <div>
      {/* Header */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 20, flexWrap: "wrap", gap: 12 }}>
        <div>
          <h2 style={{ margin: 0, fontSize: 18 }}>What's New</h2>
          <p style={{ margin: "4px 0 0", fontSize: 13, color: "#6b7280" }}>
            AI-written intelligence briefs from {totalSources} sources · company blogs, LinkedIn posts, news articles
          </p>
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
          <button
            onClick={() => setSelectedEntity(null)}
            style={{
              padding: "6px 14px", borderRadius: 6, cursor: "pointer", fontSize: 13,
              border: selectedEntity === null ? "2px solid #2563eb" : "1px solid #d1d5db",
              background: selectedEntity === null ? "#eff6ff" : "#fff",
              color: selectedEntity === null ? "#2563eb" : "#374151",
              fontWeight: selectedEntity === null ? 700 : 400,
            }}
          >All</button>
          {ENTITY_NAMES.map(n => (
            <button key={n} onClick={() => setSelectedEntity(selectedEntity === n ? null : n)}
              style={{
                padding: "6px 14px", borderRadius: 6, cursor: "pointer", fontSize: 13,
                border: selectedEntity === n ? `2px solid ${ENTITY_COLORS[n]}` : "1px solid #d1d5db",
                background: selectedEntity === n ? "#f0f9ff" : "#fff",
                color: selectedEntity === n ? ENTITY_COLORS[n] : "#374151",
                fontWeight: selectedEntity === n ? 700 : 400,
              }}
            >{n}</button>
          ))}
          <div style={{ width: 1, height: 28, background: "#e5e7eb", margin: "0 4px" }} />
          <input
            type="email"
            placeholder="Recipient email"
            value={emailTo}
            onChange={e => setEmailTo(e.target.value)}
            onKeyDown={e => e.key === "Enter" && sendEmail()}
            style={{
              padding: "6px 10px", borderRadius: 6, border: "1px solid #d1d5db",
              fontSize: 13, width: 200, outline: "none",
            }}
          />
          <button
            onClick={sendEmail}
            disabled={emailStatus === "sending" || !emailTo.trim()}
            style={{
              padding: "6px 16px", borderRadius: 6,
              cursor: (emailStatus === "sending" || !emailTo.trim()) ? "not-allowed" : "pointer",
              fontSize: 13, border: "1px solid #d1d5db",
              background: emailStatus === "sent" ? "#dcfce7" : emailStatus === "error" ? "#fee2e2" : "#fff",
              color: emailStatus === "sent" ? "#16a34a" : emailStatus === "error" ? "#dc2626" : "#374151",
              fontWeight: 500, opacity: (emailStatus === "sending" || !emailTo.trim()) ? 0.5 : 1,
            }}
          >
            {emailStatus === "sending" ? "Sending…" : emailStatus === "sent" ? "Sent!" : emailStatus === "error" ? "Failed" : "Send"}
          </button>
        </div>
      </div>

      {/* Entity article cards */}
      <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
        {filteredDigests.map(d => (
          <div key={d.entity} style={{
            background: "#fff",
            border: `2px solid ${ENTITY_COLORS[d.entity] || "#e5e7eb"}`,
            borderRadius: 14,
            padding: 24,
          }}>
            {/* Card header */}
            <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 12, marginBottom: 16, flexWrap: "wrap" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <span style={{
                  width: 12, height: 12, borderRadius: "50%",
                  background: ENTITY_COLORS[d.entity] || "#9ca3af", flexShrink: 0,
                }} />
                <h3 style={{ margin: 0, fontSize: 17, color: "#111827" }}>{d.entity}</h3>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                {d.latest_date && (
                  <span style={{
                    fontSize: 12, color: "#6b7280",
                    background: "#f9fafb", border: "1px solid #e5e7eb",
                    padding: "3px 10px", borderRadius: 8,
                  }}>
                    Latest: {formatDate(d.latest_date)}
                  </span>
                )}
                <span style={{
                  fontSize: 11, color: "#9ca3af",
                  background: "#f3f4f6", padding: "3px 8px", borderRadius: 8,
                }}>
                  {d.sources_count} source{d.sources_count !== 1 ? "s" : ""}
                </span>
              </div>
            </div>

            {/* AI article */}
            {!d.article ? (
              <p style={{ color: "#9ca3af", fontSize: 13, margin: "0 0 16px" }}>
                No recent news collected yet. Run collection to populate.
              </p>
            ) : (
              <div style={{ marginBottom: 20 }}>
                {d.article.split("\n\n").filter(p => p.trim()).map((para, i) => (
                  <p key={i}
                     style={{ margin: "0 0 12px", fontSize: 14, color: "#1f2937", lineHeight: 1.7 }}
                     dangerouslySetInnerHTML={{ __html: para.trim() }}
                  />
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}

export default function Dashboard() {
  const [view, setView] = useState("overview")
  const [overviewPlatform, setOverviewPlatform] = useState("")
  const [compare, setCompare] = useState(null)
  const [status, setStatus] = useState(null)
  const [collecting, setCollecting] = useState(false)

  const loadCompare = useCallback(() => {
    fetch(`${SA_API}/sentiment/compare`).then(r => r.json()).then(setCompare).catch(() => {})
  }, [])
  const loadStatus = useCallback(() => {
    fetch(`${SA_API}/jobs/status`).then(r => r.json()).then(setStatus).catch(() => {})
  }, [])

  useEffect(() => {
    loadCompare()
    loadStatus()
  }, [loadCompare, loadStatus])

  const collectNow = async () => {
    setCollecting(true)
    try {
      const res = await fetch(`${SA_API}/jobs/run/collect`, { method: "POST" })
      const data = await res.json()
      const r = data.result || {}
      alert(
        `Collection complete.\n` +
        `Collected: ${r.total_collected}\n` +
        `New after dedup: ${r.new_after_dedup}\n` +
        `Classified: ${r.classified}\n` +
        `Errors: ${r.errors}`
      )
      loadCompare()
      loadStatus()
    } catch (e) {
      alert("Collection failed: " + e.message)
    } finally {
      setCollecting(false)
    }
  }

  const tabs = [
    { key: "overview",  label: "Overview" },
    { key: "whatsnew",  label: "What's New" },
    { key: "compare",   label: "Compare" },
    { key: "mentions",  label: "Mentions Feed" },
    { key: "trends",    label: "Trends" },
    { key: "watch",     label: "Competitor Watch" },
  ]

  return (
    <div style={{ maxWidth: 1200, margin: "0 auto", padding: 24 }}>
      <header style={{ marginBottom: 24 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 12 }}>
          <div>
            <h1 style={{ margin: 0 }}>MFD Competitive Intelligence — Sentiment Analysis</h1>
            <p style={{ color: "#6b7280", margin: "6px 0 0", fontSize: 14 }}>
              Monitoring Compoundexpress · Investwell · RedVision
            </p>
            <div style={{ display: "flex", gap: 12, marginTop: 8 }}>
              <a href="/daily-mentions" style={{ fontSize: 12, color: "#2563eb" }}>Daily Mentions + Email →</a>
            </div>
          </div>
          <div style={{ textAlign: "right" }}>
            <button onClick={collectNow} disabled={collecting}
                    style={{
                      padding: "10px 18px", borderRadius: 8, border: "none",
                      background: collecting ? "#9ca3af" : "#2563eb", color: "#fff",
                      fontWeight: 600, cursor: collecting ? "default" : "pointer"
                    }}>
              {collecting ? "Collecting..." : "Collect Now"}
            </button>
            <p style={{ fontSize: 12, color: "#9ca3af", marginTop: 6 }}>
              Last run: {status?.last_run?.started_at ? new Date(status.last_run.started_at).toLocaleString() : "never"}
            </p>
          </div>
        </div>

        <div style={{ display: "flex", gap: 8, marginTop: 20, borderBottom: "1px solid #e5e7eb" }}>
          {tabs.map(t => (
            <button key={t.key} onClick={() => setView(t.key)}
                    style={{
                      padding: "10px 16px", border: "none", background: "none",
                      cursor: "pointer", fontWeight: view === t.key ? 700 : 400,
                      color: view === t.key ? "#2563eb" : "#6b7280",
                      borderBottom: view === t.key ? "2px solid #2563eb" : "2px solid transparent"
                    }}>
              {t.label}
            </button>
          ))}
        </div>
      </header>

      <main>
        {view === "overview"  && <OverviewView platform={overviewPlatform} setOverviewPlatform={setOverviewPlatform} />}
        {view === "whatsnew"  && <WhatsNewView />}
        {view === "compare"   && <CompareView compare={compare} />}
        {view === "mentions"  && <MentionsView />}
        {view === "trends"    && <TrendsView />}
        {view === "watch"     && <CompetitorWatchView />}
      </main>
    </div>
  )
}
