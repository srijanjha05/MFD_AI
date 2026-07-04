"use client"

import { useEffect, useState, useCallback } from "react"

const SA_API = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api") + "/sa"
const DEFAULT_EMAIL = "srijanjha2005@gmail.com"

const COLORS = {
  positive: { bg: "#dcfce7", text: "#16a34a" },
  negative: { bg: "#fee2e2", text: "#dc2626" },
  neutral:  { bg: "#f3f4f6", text: "#6b7280" },
  mixed:    { bg: "#fef3c7", text: "#d97706" },
}

const ENTITY_COLORS = {
  "Compoundexpress": "#2563eb",
  "JezzMoney":       "#7c3aed",
  "AssetPlus":       "#db2777",
  "AdvisorKhoj":     "#d97706",
  "Investwell":      "#059669",
  "RedVision":       "#0ea5e9",
  "DSPMutualFund":   "#f97316",
}

const ENTITY_NAMES = [
  "Compoundexpress", "JezzMoney", "AssetPlus",
  "AdvisorKhoj", "Investwell", "RedVision", "DSPMutualFund"
]

const ENTITY_OWN_DOMAINS = {
  "Compoundexpress": { own_domains: ["compoundexpress.com", "compoundexpress.in"], own_handles: ["compoundexpress"] },
  "JezzMoney":       { own_domains: ["jezzmoney.com"],                              own_handles: ["jezzmoney"] },
  "AssetPlus":       { own_domains: ["assetplus.in"],                               own_handles: ["assetplus", "assetplusmf"] },
  "AdvisorKhoj":     { own_domains: ["advisorkhoj.com"],                            own_handles: ["advisorkhoj"] },
  "Investwell":      { own_domains: ["investwellonline.com"],                       own_handles: ["investwell", "investwellsoftware", "mint-by-investwell"] },
  "RedVision":       { own_domains: ["redvisiontechnologies.com"],                  own_handles: ["redvisiontechnologies", "redvision"] },
  "DSPMutualFund":   { own_domains: ["dspim.com", "dspblackrock.com"],              own_handles: ["dspim", "dspmutualfund", "dsp_mf"] },
}

const OWNED_PLATFORM_DOMAINS = [
  "linkedin.com", "facebook.com", "instagram.com",
  "twitter.com", "x.com", "youtube.com",
  "apps.apple.com", "play.google.com",
]

function isFirstParty(url, entity) {
  if (!url || !entity) return false
  const cfg = ENTITY_OWN_DOMAINS[entity]
  if (!cfg) return false
  try {
    const netloc = new URL(url).hostname.toLowerCase().replace(/^www\./, "")
    if (cfg.own_domains.some(d => netloc === d || netloc.endsWith("." + d))) return true
    if (OWNED_PLATFORM_DOMAINS.some(d => netloc === d || netloc.endsWith("." + d))) {
      const lower = url.toLowerCase()
      return cfg.own_handles.some(h => lower.includes(h))
    }
  } catch (_) {}
  return false
}

function isoToday() {
  return new Date().toISOString().slice(0, 10)
}

function isoNDaysAgo(n) {
  const d = new Date()
  d.setDate(d.getDate() - n)
  return d.toISOString().slice(0, 10)
}

function formatDate(iso) {
  if (!iso) return ""
  return new Date(iso).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" })
}

function SentimentBadge({ sentiment }) {
  const c = COLORS[sentiment] || COLORS.neutral
  return (
    <span style={{
      background: c.bg, color: c.text, padding: "2px 8px",
      borderRadius: 10, fontSize: 11, fontWeight: 600, textTransform: "capitalize"
    }}>
      {sentiment}
    </span>
  )
}

function FirstPartyBadge() {
  return (
    <span style={{
      background: "#fef9c3", color: "#854d0e", padding: "2px 6px",
      borderRadius: 4, fontSize: 10, fontWeight: 700, textTransform: "uppercase",
      letterSpacing: "0.5px", border: "1px solid #fde047"
    }}>
      1st Party
    </span>
  )
}

function MentionRow({ m }) {
  const dateStr = m.published_at ? formatDate(m.published_at) : m.collected_at ? formatDate(m.collected_at) : "—"
  const firstParty = isFirstParty(m.source_url, m.entity)
  return (
    <div style={{
      display: "flex", flexDirection: "column", gap: 4,
      padding: "10px 14px", borderBottom: "1px solid #f3f4f6"
    }}>
      <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
        <span style={{
          background: "#eef2ff", color: ENTITY_COLORS[m.entity] || "#374151",
          padding: "2px 8px", borderRadius: 10, fontSize: 11, fontWeight: 700
        }}>
          {m.entity}
        </span>
        <SentimentBadge sentiment={m.sentiment} />
        {firstParty && <FirstPartyBadge />}
        {m.platform && (
          <span style={{ fontSize: 11, color: "#9ca3af" }}>{m.platform}</span>
        )}
        <span style={{ fontSize: 11, color: "#9ca3af" }}>{dateStr}</span>
      </div>
      {m.key_phrase && (
        <p style={{ margin: 0, fontSize: 12, fontStyle: "italic", color: "#374151" }}>"{m.key_phrase}"</p>
      )}
      {m.source_url ? (
        <a href={m.source_url} target="_blank" rel="noopener noreferrer"
           style={{ fontSize: 12, color: "#2563eb", wordBreak: "break-all" }}>
          {m.source_url}
        </a>
      ) : (
        <span style={{ fontSize: 12, color: "#d1d5db" }}>No URL</span>
      )}
    </div>
  )
}

function EntityGroup({ entity, mentions }) {
  const [open, setOpen] = useState(true)
  const pos = mentions.filter(m => m.sentiment === "positive").length
  const neg = mentions.filter(m => m.sentiment === "negative").length
  const total = mentions.length

  return (
    <div style={{
      border: "1px solid #e5e7eb", borderRadius: 10, overflow: "hidden", marginBottom: 12
    }}>
      <button
        onClick={() => setOpen(o => !o)}
        style={{
          width: "100%", textAlign: "left", padding: "12px 16px",
          background: "#f9fafb", border: "none", cursor: "pointer",
          display: "flex", alignItems: "center", gap: 10
        }}
      >
        <span style={{
          width: 10, height: 10, borderRadius: "50%",
          background: ENTITY_COLORS[entity] || "#9ca3af", flexShrink: 0
        }} />
        <strong style={{ fontSize: 14 }}>{entity}</strong>
        <span style={{ fontSize: 12, color: "#6b7280" }}>
          {total} mention{total !== 1 ? "s" : ""}
          {total > 0 && ` · ${Math.round(pos/total*100)}% pos · ${Math.round(neg/total*100)}% neg`}
        </span>
        <span style={{ marginLeft: "auto", fontSize: 12, color: "#9ca3af" }}>
          {open ? "▲" : "▼"}
        </span>
      </button>
      {open && (
        <div>
          {mentions.map((m, i) => <MentionRow key={m.id || i} m={m} />)}
        </div>
      )}
    </div>
  )
}

export default function DailyMentions() {
  const today = isoToday()
  const [dateFrom, setDateFrom] = useState(isoNDaysAgo(7))
  const [dateTo, setDateTo]     = useState(today)
  const [entityFilter, setEntityFilter] = useState("")
  const [platformFilter, setPlatformFilter] = useState("")
  const [sentimentFilter, setSentimentFilter] = useState("")
  const [platforms, setPlatforms] = useState([])
  const [mentions, setMentions] = useState(null)
  const [loading, setLoading]   = useState(false)

  const [dateField, setDateField] = useState("published_at")

  const [emailTo, setEmailTo]   = useState(DEFAULT_EMAIL)
  const [sending, setSending]   = useState(false)
  const [emailResult, setEmailResult] = useState(null)
  const [showEmailPanel, setShowEmailPanel] = useState(false)

  useEffect(() => {
    fetch(`${SA_API}/sentiment/platforms`)
      .then(r => r.json())
      .then(d => setPlatforms(d.platforms || []))
      .catch(() => {})
  }, [])

  const load = useCallback(() => {
    setLoading(true)
    setEmailResult(null)
    const params = new URLSearchParams({ limit: "500" })
    if (dateFrom) params.set("date_from", dateFrom)
    if (dateTo)   params.set("date_to", dateTo)
    if (entityFilter) params.set("entity", entityFilter)
    if (platformFilter) params.set("platform", platformFilter)
    if (sentimentFilter) params.set("sentiment", sentimentFilter)
    params.set("date_field", dateField)
    fetch(`${SA_API}/sentiment/daily-mentions?${params}`)
      .then(r => r.json())
      .then(d => setMentions(d.mentions || []))
      .catch(() => setMentions([]))
      .finally(() => setLoading(false))
  }, [dateFrom, dateTo, entityFilter, platformFilter, sentimentFilter, dateField])

  useEffect(() => { load() }, [load])

  const setQuickRange = (from, to) => {
    setDateFrom(from)
    setDateTo(to)
  }

  const sendEmail = async () => {
    setSending(true)
    setEmailResult(null)
    try {
      const res = await fetch(`${SA_API}/email/send-daily-mentions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          to_email: emailTo,
          date_from: dateFrom,
          date_to: dateTo,
          mentions: mentions || [],
        }),
      })
      const data = await res.json()
      setEmailResult(data)
    } catch (e) {
      setEmailResult({ status: "error", message: e.message })
    } finally {
      setSending(false)
    }
  }

  // Group by entity
  const byEntity = {}
  for (const m of mentions || []) {
    const key = m.entity || "Unknown"
    if (!byEntity[key]) byEntity[key] = []
    byEntity[key].push(m)
  }
  const entityKeys = ENTITY_NAMES.filter(n => byEntity[n])
  const otherKeys  = Object.keys(byEntity).filter(k => !ENTITY_NAMES.includes(k))

  const totalCount  = (mentions || []).length
  const urlCount    = (mentions || []).filter(m => m.source_url).length

  // Sentiment brief computation
  const allMentions = mentions || []
  const briefTotal = allMentions.length
  const briefPos = allMentions.filter(m => m.sentiment === "positive").length
  const briefNeg = allMentions.filter(m => m.sentiment === "negative").length
  const briefNeu = allMentions.filter(m => m.sentiment === "neutral").length
  const briefMix = allMentions.filter(m => m.sentiment === "mixed").length
  const posPct = briefTotal ? Math.round(briefPos / briefTotal * 100) : 0
  const negPct = briefTotal ? Math.round(briefNeg / briefTotal * 100) : 0
  const neuPct = briefTotal ? Math.round(briefNeu / briefTotal * 100) : 0
  const mixPct = briefTotal ? Math.round(briefMix / briefTotal * 100) : 0

  const dominantSentiment = briefTotal === 0 ? null
    : [["positive", briefPos], ["negative", briefNeg], ["neutral", briefNeu], ["mixed", briefMix]]
        .sort((a, b) => b[1] - a[1])[0][0]

  function briefLabel() {
    const parts = []
    if (platformFilter) parts.push(platformFilter)
    if (entityFilter) parts.push(entityFilter)
    const dateLabel = dateFrom === dateTo
      ? formatDate(dateFrom)
      : `${formatDate(dateFrom)} – ${formatDate(dateTo)}`
    parts.push(dateLabel)
    return parts.join(" · ")
  }

  function briefNarrative() {
    if (!briefTotal) return "No mentions in this selection."
    const dominant = dominantSentiment
    const pct = dominant === "positive" ? posPct : dominant === "negative" ? negPct : dominant === "neutral" ? neuPct : mixPct
    const toneMap = { positive: "predominantly positive", negative: "predominantly negative", neutral: "largely neutral", mixed: "mixed" }
    const tone = toneMap[dominant] || dominant
    let line = `Overall sentiment is ${tone} (${pct}%)`
    if (dominant !== "negative" && negPct >= 10) line += ` with ${negPct}% negative mentions`
    if (dominant !== "positive" && posPct >= 10) line += ` and ${posPct}% positive`
    return line + "."
  }

  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: 24 }}>
      <header style={{ marginBottom: 20 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 12 }}>
          <div>
            <h1 style={{ margin: 0, fontSize: 22 }}>Daily Mentions</h1>
            <p style={{ color: "#6b7280", margin: "4px 0 0", fontSize: 13 }}>
              All mentions across all companies, filtered by date
            </p>
            <a href="/competitive-intelligence" style={{ fontSize: 12, color: "#2563eb" }}>← Back to Competitive Intelligence</a>
          </div>
          <button
            onClick={() => setShowEmailPanel(p => !p)}
            style={{
              padding: "10px 18px", borderRadius: 8, border: "none",
              background: "#2563eb", color: "#fff", fontWeight: 600, cursor: "pointer"
            }}
          >
            Email These Mentions
          </button>
        </div>
      </header>

      {/* Email panel */}
      {showEmailPanel && (
        <div style={{
          background: "#eff6ff", border: "1px solid #bfdbfe", borderRadius: 10,
          padding: 16, marginBottom: 20
        }}>
          <h3 style={{ margin: "0 0 12px", fontSize: 15, color: "#1d4ed8" }}>Send Mentions via Email</h3>
          <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
            <label style={{ fontSize: 13, color: "#374151" }}>To:</label>
            <input
              type="email" value={emailTo}
              onChange={e => setEmailTo(e.target.value)}
              style={{ padding: "7px 12px", borderRadius: 6, border: "1px solid #93c5fd", fontSize: 13, minWidth: 240 }}
            />
            <button
              onClick={sendEmail} disabled={sending || !mentions || mentions.length === 0}
              style={{
                padding: "8px 16px", borderRadius: 6, border: "none",
                background: (sending || !mentions || mentions.length === 0) ? "#93c5fd" : "#1d4ed8",
                color: "#fff", fontWeight: 600, cursor: "pointer", fontSize: 13
              }}
            >
              {sending ? "Sending..." : `Send ${totalCount} mentions`}
            </button>
          </div>
          <p style={{ fontSize: 12, color: "#6b7280", margin: "8px 0 0" }}>
            Will send {totalCount} mentions ({urlCount} with links) for {dateFrom} → {dateTo}
            {" "}· filtered by <strong>{dateField === "published_at" ? "publish date" : "collection date"}</strong>
          </p>
          {emailResult && (
            <div style={{
              marginTop: 10, padding: "8px 12px", borderRadius: 6,
              background: emailResult.status === "sent" ? "#dcfce7" : "#fee2e2",
              color: emailResult.status === "sent" ? "#16a34a" : "#dc2626",
              fontSize: 13, fontWeight: 600
            }}>
              {emailResult.status === "sent"
                ? `Sent to ${emailResult.to} · Resend ID: ${emailResult.resend_id}`
                : `Error: ${emailResult.message}`}
            </div>
          )}
        </div>
      )}

      {/* Filters */}
      <div style={{
        background: "#fff", border: "1px solid #e5e7eb", borderRadius: 10,
        padding: 16, marginBottom: 20, display: "flex", flexDirection: "column", gap: 12
      }}>
        <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
          <span style={{ fontSize: 12, color: "#6b7280" }}>Filter by:</span>
          {[
            ["published_at", "Published date"],
            ["collected_at", "Collection date"],
          ].map(([val, label]) => (
            <button
              key={val}
              onClick={() => setDateField(val)}
              style={{
                padding: "5px 12px", borderRadius: 6, border: "1px solid #d1d5db",
                background: dateField === val ? "#eff6ff" : "#fff",
                color: dateField === val ? "#1d4ed8" : "#374151",
                fontSize: 12, cursor: "pointer", fontWeight: dateField === val ? 700 : 400
              }}
            >
              {label}
            </button>
          ))}
        </div>

        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <span style={{ fontSize: 12, color: "#6b7280", alignSelf: "center" }}>Quick range:</span>
          {[
            ["Today",    isoToday(),      isoToday()     ],
            ["Yesterday",isoNDaysAgo(1),  isoNDaysAgo(1) ],
            ["Last 7d",  isoNDaysAgo(7),  isoToday()     ],
            ["Last 30d", isoNDaysAgo(30), isoToday()     ],
          ].map(([label, from, to]) => (
            <button
              key={label}
              onClick={() => setQuickRange(from, to)}
              style={{
                padding: "5px 12px", borderRadius: 6, border: "1px solid #d1d5db",
                background: (dateFrom === from && dateTo === to) ? "#eff6ff" : "#fff",
                color: (dateFrom === from && dateTo === to) ? "#1d4ed8" : "#374151",
                fontSize: 12, cursor: "pointer", fontWeight: (dateFrom === from && dateTo === to) ? 700 : 400
              }}
            >
              {label}
            </button>
          ))}
        </div>

        <div style={{ display: "flex", gap: 12, alignItems: "center", flexWrap: "wrap" }}>
          <label style={{ fontSize: 13, color: "#374151", display: "flex", alignItems: "center", gap: 6 }}>
            From:
            <input type="date" value={dateFrom} onChange={e => setDateFrom(e.target.value)}
                   style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid #d1d5db", fontSize: 13 }} />
          </label>
          <label style={{ fontSize: 13, color: "#374151", display: "flex", alignItems: "center", gap: 6 }}>
            To:
            <input type="date" value={dateTo} onChange={e => setDateTo(e.target.value)}
                   style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid #d1d5db", fontSize: 13 }} />
          </label>
          <select value={entityFilter} onChange={e => setEntityFilter(e.target.value)}
                  style={{ padding: "7px 12px", borderRadius: 6, border: "1px solid #d1d5db", fontSize: 13 }}>
            <option value="">All companies</option>
            {ENTITY_NAMES.map(n => <option key={n} value={n}>{n}</option>)}
          </select>
          <select value={platformFilter} onChange={e => setPlatformFilter(e.target.value)}
                  style={{ padding: "7px 12px", borderRadius: 6, border: "1px solid #d1d5db", fontSize: 13 }}>
            <option value="">All platforms</option>
            {platforms.map(p => <option key={p} value={p}>{p}</option>)}
          </select>
        </div>

        <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
          <span style={{ fontSize: 12, color: "#6b7280" }}>Sentiment:</span>
          {[
            { value: "",         label: "All",      bg: "#f3f4f6", text: "#374151", activeBg: "#e5e7eb"  },
            { value: "positive", label: "Positive", bg: "#dcfce7", text: "#16a34a", activeBg: "#bbf7d0"  },
            { value: "negative", label: "Negative", bg: "#fee2e2", text: "#dc2626", activeBg: "#fecaca"  },
            { value: "neutral",  label: "Neutral",  bg: "#f3f4f6", text: "#6b7280", activeBg: "#e5e7eb"  },
            { value: "mixed",    label: "Mixed",    bg: "#fef3c7", text: "#d97706", activeBg: "#fde68a"  },
          ].map(({ value, label, bg, text, activeBg }) => {
            const active = sentimentFilter === value
            return (
              <button
                key={value}
                onClick={() => setSentimentFilter(value)}
                style={{
                  padding: "5px 12px", borderRadius: 6, fontSize: 12, cursor: "pointer",
                  border: active ? "1.5px solid currentColor" : "1px solid #d1d5db",
                  background: active ? activeBg : bg,
                  color: text,
                  fontWeight: active ? 700 : 400,
                }}
              >
                {label}
              </button>
            )
          })}
        </div>
      </div>

      {/* Summary bar */}
      {mentions !== null && !loading && (
        <div style={{
          display: "flex", gap: 16, marginBottom: 16, flexWrap: "wrap", fontSize: 13, color: "#374151"
        }}>
          <span><strong>{totalCount}</strong> mentions</span>
          <span><strong>{urlCount}</strong> with links</span>
          <span><strong>{Object.keys(byEntity).length}</strong> companies</span>
          {loading && <span style={{ color: "#9ca3af" }}>Loading...</span>}
        </div>
      )}

      {/* Content Sentiment Brief */}
      {!loading && mentions !== null && briefTotal > 0 && (
        <div style={{
          background: "#fff", border: "1px solid #e5e7eb", borderRadius: 10,
          padding: 18, marginBottom: 20
        }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 8, marginBottom: 14 }}>
            <div>
              <span style={{ fontSize: 11, fontWeight: 700, color: "#6b7280", textTransform: "uppercase", letterSpacing: 1 }}>
                Content Sentiment Brief
              </span>
              <p style={{ margin: "2px 0 0", fontSize: 12, color: "#9ca3af" }}>{briefLabel()}</p>
            </div>
            <span style={{
              padding: "4px 12px", borderRadius: 20, fontSize: 12, fontWeight: 700,
              background: COLORS[dominantSentiment]?.bg || "#f3f4f6",
              color: COLORS[dominantSentiment]?.text || "#374151",
              textTransform: "capitalize"
            }}>
              {dominantSentiment}
            </span>
          </div>

          {/* Stacked bar */}
          <div style={{ display: "flex", height: 10, borderRadius: 6, overflow: "hidden", marginBottom: 12 }}>
            {posPct > 0 && <div style={{ width: `${posPct}%`, background: "#16a34a" }} title={`Positive ${posPct}%`} />}
            {negPct > 0 && <div style={{ width: `${negPct}%`, background: "#dc2626" }} title={`Negative ${negPct}%`} />}
            {mixPct > 0 && <div style={{ width: `${mixPct}%`, background: "#d97706" }} title={`Mixed ${mixPct}%`} />}
            {neuPct > 0 && <div style={{ width: `${neuPct}%`, background: "#d1d5db" }} title={`Neutral ${neuPct}%`} />}
          </div>

          {/* Breakdown numbers */}
          <div style={{ display: "flex", gap: 20, flexWrap: "wrap", marginBottom: 10 }}>
            {[
              { label: "Positive", count: briefPos, pct: posPct, color: "#16a34a" },
              { label: "Negative", count: briefNeg, pct: negPct, color: "#dc2626" },
              { label: "Mixed",    count: briefMix, pct: mixPct, color: "#d97706" },
              { label: "Neutral",  count: briefNeu, pct: neuPct, color: "#6b7280" },
            ].map(({ label, count, pct, color }) => count > 0 && (
              <div key={label} style={{ display: "flex", flexDirection: "column", gap: 2 }}>
                <span style={{ fontSize: 18, fontWeight: 700, color }}>{pct}%</span>
                <span style={{ fontSize: 11, color: "#9ca3af" }}>{label} · {count}</span>
              </div>
            ))}
          </div>

          <p style={{ margin: 0, fontSize: 13, color: "#374151", fontStyle: "italic" }}>{briefNarrative()}</p>
        </div>
      )}

      {loading && <p style={{ color: "#9ca3af" }}>Loading...</p>}

      {!loading && mentions !== null && mentions.length === 0 && (
        <div style={{
          textAlign: "center", padding: 40, color: "#9ca3af",
          background: "#fff", borderRadius: 10, border: "1px solid #e5e7eb"
        }}>
          No mentions found for the selected date range.
        </div>
      )}

      {!loading && [...entityKeys, ...otherKeys].map(entity => (
        <EntityGroup key={entity} entity={entity} mentions={byEntity[entity] || []} />
      ))}
    </div>
  )
}
