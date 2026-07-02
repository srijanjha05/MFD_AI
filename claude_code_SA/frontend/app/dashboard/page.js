"use client"

import { useEffect, useState, useCallback } from "react"
import {
  BarChart, Bar, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, LineChart, Line
} from "recharts"

const API_BASE = "http://localhost:8002"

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
    fetch(`${API_BASE}/api/sentiment/platforms`)
      .then(r => r.json())
      .then(d => setPlatforms(d.platforms || []))
      .catch(() => setPlatforms([]))
  }, [])

  const load = useCallback(() => {
    const params = platform ? `?platform=${encodeURIComponent(platform)}` : ""
    fetch(`${API_BASE}/api/sentiment/overview${params}`)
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
    fetch(`${API_BASE}/api/sentiment/date-range`).then(r => r.json()).then(setRange).catch(() => {})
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

function MentionsView() {
  const [entity, setEntity] = useState("")
  const [sentiment, setSentiment] = useState(null)
  const [platform, setPlatform] = useState("")
  const [hideDomain, setHideDomain] = useState("")
  const [hideFirstParty, setHideFirstParty] = useState(false)
  const [platforms, setPlatforms] = useState([])
  const [mentions, setMentions] = useState(null)

  useEffect(() => {
    fetch(`${API_BASE}/api/sentiment/platforms`)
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
    fetch(`${API_BASE}/api/sentiment/mentions?${params}`)
      .then(r => r.json())
      .then(d => setMentions(d.mentions))
      .catch(() => setMentions([]))
  }, [entity, sentiment, platform, hideDomain, hideFirstParty])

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
          {(entity || sentiment || platform) ? " (filtered)" : " · all time"}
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
    fetch(`${API_BASE}/api/sentiment/trend?entity=${entity}&weeks=4`)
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

  useEffect(() => {
    setLoading(true)
    setError(null)
    fetch(`${API_BASE}/api/news/digest`)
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
    setEmailStatus("sending")
    fetch(`${API_BASE}/api/email/send-whats-new`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({}) })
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
          <button
            onClick={sendEmail}
            disabled={emailStatus === "sending"}
            style={{
              padding: "6px 16px", borderRadius: 6, cursor: emailStatus === "sending" ? "not-allowed" : "pointer",
              fontSize: 13, border: "1px solid #d1d5db",
              background: emailStatus === "sent" ? "#dcfce7" : emailStatus === "error" ? "#fee2e2" : "#fff",
              color: emailStatus === "sent" ? "#16a34a" : emailStatus === "error" ? "#dc2626" : "#374151",
              fontWeight: 500, opacity: emailStatus === "sending" ? 0.6 : 1,
            }}
          >
            {emailStatus === "sending" ? "Sending…" : emailStatus === "sent" ? "Sent!" : emailStatus === "error" ? "Failed" : "Send Email"}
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
    fetch(`${API_BASE}/api/sentiment/compare`).then(r => r.json()).then(setCompare).catch(() => {})
  }, [])
  const loadStatus = useCallback(() => {
    fetch(`${API_BASE}/api/jobs/status`).then(r => r.json()).then(setStatus).catch(() => {})
  }, [])

  useEffect(() => {
    loadCompare()
    loadStatus()
  }, [loadCompare, loadStatus])

  const collectNow = async () => {
    setCollecting(true)
    try {
      const res = await fetch(`${API_BASE}/api/jobs/run/collect`, { method: "POST" })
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
              <a href="/scraper" style={{ fontSize: 12, color: "#7c3aed" }}>Scraper view</a>
              <a href="/daily-mentions" style={{ fontSize: 12, color: "#2563eb" }}>Daily Mentions + Email</a>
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
      </main>
    </div>
  )
}
