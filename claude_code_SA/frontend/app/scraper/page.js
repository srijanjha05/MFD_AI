"use client"

import { useEffect, useState } from "react"

const API_BASE = "http://localhost:8002"

const COLORS = {
  positive: { bg: "#dcfce7", text: "#16a34a", bar: "#16a34a" },
  negative: { bg: "#fee2e2", text: "#dc2626", bar: "#dc2626" },
  neutral:  { bg: "#f3f4f6", text: "#6b7280", bar: "#9ca3af" },
  mixed:    { bg: "#fef3c7", text: "#d97706", bar: "#d97706" },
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
const SENTIMENTS = ["positive", "negative", "neutral", "mixed"]

const SOURCE_ICONS = {
  google: "🔎",
  reddit: "🔴",
  new_reddit: "🟠",
  quora: "❓",
  g2: "🧩",
  capterra: "🗂️",
  valuepickr: "📈",
  moneycontrol: "💹",
}

const FETCH_METHOD_BADGES = {
  selenium: { label: "selenium", bg: "#dbeafe", color: "#1d4ed8" },
  failed:   { label: "failed",   bg: "#fee2e2", color: "#dc2626" },
}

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

function SourceBar({ bucket, label }) {
  if (!bucket || bucket.total === 0) {
    return <div style={{ fontSize: 12, color: "#9ca3af" }}>{label}: no data</div>
  }
  return (
    <div>
      <div style={{ fontSize: 11, fontWeight: 700, color: "#6b7280", marginBottom: 4 }}>
        {label} · {bucket.total} mentions
      </div>
      <div style={{ display: "flex", height: 8, borderRadius: 4, overflow: "hidden" }}>
        {bucket.positive_pct > 0 && <div style={{ width: `${bucket.positive_pct}%`, background: COLORS.positive.bar }} />}
        {bucket.neutral_pct > 0 && <div style={{ width: `${bucket.neutral_pct}%`, background: COLORS.neutral.bar }} />}
        {bucket.negative_pct > 0 && <div style={{ width: `${bucket.negative_pct}%`, background: COLORS.negative.bar }} />}
        {bucket.mixed_pct > 0 && <div style={{ width: `${bucket.mixed_pct}%`, background: COLORS.mixed.bar }} />}
      </div>
      <div style={{ display: "flex", gap: 10, marginTop: 4, fontSize: 11 }}>
        <span style={{ color: COLORS.positive.text }}>{bucket.positive_pct}% pos</span>
        <span style={{ color: COLORS.negative.text }}>{bucket.negative_pct}% neg</span>
      </div>
    </div>
  )
}

function CompareView() {
  const [compare, setCompare] = useState(null)

  useEffect(() => {
    fetch(`${API_BASE}/api/scraper/compare`).then(r => r.json()).then(setCompare).catch(() => setCompare({ comparison: [] }))
  }, [])

  if (!compare) return <p>Loading...</p>

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      {compare.comparison.map(row => (
        <div key={row.entity} style={{
          background: "#fff", border: "1px solid #e5e7eb", borderRadius: 10, padding: 16,
          borderLeft: `4px solid ${ENTITY_COLORS[row.entity] || "#6b7280"}`
        }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
            <strong>{row.entity}</strong>
            <span style={{
              padding: "3px 12px", borderRadius: 20, fontSize: 12, fontWeight: 600,
              background: row.methods_agree ? "#dcfce7" : "#fee2e2",
              color: row.methods_agree ? "#16a34a" : "#dc2626"
            }}>
              {row.methods_agree ? "Methods agree" : "Methods diverge"}
            </span>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
            <SourceBar bucket={row.api} label="API (Serper + NewsAPI)" />
            <SourceBar bucket={row.scraper} label="Scraper (Selenium sources)" />
          </div>
        </div>
      ))}
    </div>
  )
}

function ScraperMentionCard({ m }) {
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
          <span title="Published by the company itself — not independent coverage" style={{
            background: "#fef3c7", color: "#92400e",
            padding: "2px 10px", borderRadius: 12, fontSize: 11, fontWeight: 700
          }}>
            First-party
          </span>
        )}
        {m.publication_name && <span style={{ fontSize: 12, color: "#9ca3af" }}>· {m.publication_name}</span>}
        {m.scrape_method && (
          <span style={{ fontSize: 12, color: "#6b7280" }}>
            {SOURCE_ICONS[m.scrape_method] || "🌐"} {m.scrape_method}
          </span>
        )}
        {m.fetch_method && (
          <span style={{
            background: FETCH_METHOD_BADGES[m.fetch_method]?.bg || "#f3f4f6",
            color: FETCH_METHOD_BADGES[m.fetch_method]?.color || "#374151",
            padding: "1px 8px",
            borderRadius: 20,
            fontSize: 11,
            fontWeight: 500,
          }}>
            via {m.fetch_method}
          </span>
        )}
      </div>
      {m.key_phrase && (
        <p style={{ fontSize: 13, fontStyle: "italic", color: "#374151", margin: "4px 0" }}>"{m.key_phrase}"</p>
      )}
      <p style={{ fontSize: 13, color: "#6b7280", margin: "4px 0" }}>
        {(m.raw_text || "").slice(0, 220)}{(m.raw_text || "").length > 220 ? "..." : ""}
      </p>
      {m.source_url && (
        <a href={m.source_url} target="_blank" rel="noopener noreferrer" style={{ fontSize: 12, color: "#2563eb" }}>
          {m.source_url}
        </a>
      )}
    </div>
  )
}

function ScraperMentionsView() {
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
    const params = new URLSearchParams({ limit: "100" })
    if (entity) params.set("entity", entity)
    if (sentiment) params.set("sentiment", sentiment)
    if (platform) params.set("platform", platform)
    if (hideDomain.trim()) params.set("hide_domain", hideDomain.trim())
    if (hideFirstParty) params.set("hide_first_party", "true")
    fetch(`${API_BASE}/api/scraper/mentions?${params}`)
      .then(r => r.json())
      .then(d => setMentions(d.mentions))
      .catch(() => setMentions([]))
  }, [entity, sentiment, platform, hideDomain, hideFirstParty])

  // Group by platform, same pattern as the main dashboard's Mentions Feed.
  const grouped = {}
  for (const m of mentions || []) {
    const key = m.platform || "Other"
    if (!grouped[key]) grouped[key] = []
    grouped[key].push(m)
  }
  const groupKeys = Object.keys(grouped).sort((a, b) => grouped[b].length - grouped[a].length)

  return (
    <div>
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
               placeholder="Hide domain (e.g. reddit.com)"
               style={{ padding: 8, borderRadius: 6, border: "1px solid #d1d5db", fontSize: 13, minWidth: 200 }} />
        {hideDomain && (
          <button onClick={() => setHideDomain("")}
                  style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid #d1d5db", background: "#fff", cursor: "pointer", fontSize: 12 }}>
            Clear
          </button>
        )}
        <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 13, color: "#374151", cursor: "pointer" }}>
          <input type="checkbox" checked={hideFirstParty}
                 onChange={e => setHideFirstParty(e.target.checked)} />
          Hide first-party (company's own posts/listings)
        </label>
      </div>

      {mentions === null && <p>Loading...</p>}
      {mentions !== null && mentions.length === 0 && (
        <p style={{ color: "#9ca3af" }}>
          No scraped mentions match these filters. Click "Scrape Now" above to collect more.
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
              {grouped[key].map(m => <ScraperMentionCard key={m.id} m={m} />)}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default function ScraperDashboard() {
  const [view, setView] = useState("mentions")
  const [scraping, setScraping] = useState(false)
  const [lastResult, setLastResult] = useState(null)

  const scrapeNow = async () => {
    setScraping(true)
    try {
      const res = await fetch(`${API_BASE}/api/scraper/run`, { method: "POST" })
      const data = await res.json()
      setLastResult(data.result || null)
      const r = data.result || {}
      alert(
        `Scraping complete.\n` +
        `Scraped: ${r.total_scraped}\n` +
        `New after dedup: ${r.new_after_dedup}\n` +
        `Classified: ${r.classified}\n` +
        `Blocked/empty: ${r.blocked_or_empty}\n` +
        `Irrelevant (filtered): ${r.irrelevant_skipped}\n` +
        `Errors: ${r.errors}\n\n` +
        `Note: sites that detect and block Selenium return no results for that URL. This is expected and handled gracefully.`
      )
    } catch (e) {
      alert("Scrape failed: " + e.message)
    } finally {
      setScraping(false)
    }
  }

  return (
    <div style={{ maxWidth: 1100, margin: "0 auto", padding: 24 }}>
      <header style={{ marginBottom: 24 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 12 }}>
          <div>
            <h1 style={{ margin: 0 }}>Web Scraping Sentiment — Selenium Sources</h1>
            <p style={{ color: "#6b7280", margin: "6px 0 0" }}>
              Second collection method, additive to the Serper/NewsAPI dashboard.
              Stores under the same tables with source="scraper".
            </p>
            <a href="/dashboard" style={{ fontSize: 12, color: "#2563eb" }}>← Back to main dashboard</a>
          </div>
          <div style={{ textAlign: "right" }}>
            <button onClick={scrapeNow} disabled={scraping}
                    style={{
                      padding: "10px 18px", borderRadius: 8, border: "none",
                      background: scraping ? "#9ca3af" : "#7c3aed", color: "#fff",
                      fontWeight: 600, cursor: scraping ? "default" : "pointer"
                    }}>
              {scraping ? "Scraping..." : "Scrape Now"}
            </button>
            {lastResult && (
              <p style={{ fontSize: 12, color: "#9ca3af", marginTop: 6 }}>
                Last run: {lastResult.classified} classified, {lastResult.errors} errors
              </p>
            )}
          </div>
        </div>

        <div style={{background:"#dbeafe", border:"1px solid #1d4ed8",
                     borderRadius:8, padding:"10px 16px", marginTop:20,
                     marginBottom:24, fontSize:13, color:"#1e40af"}}>
          🌐 <strong>Selenium headless Chrome:</strong> Pages are fetched using
          a real Chrome browser running headlessly. JavaScript renders fully
          before extraction — better results than plain HTTP requests.
          Sources: Google, Reddit, Quora, G2, Capterra, ValuePickr, and
          MoneyControl. Fetching starts with the fastest method and escalates
          to Selenium or Playwright when needed.
        </div>

        <div style={{ display: "flex", gap: 8, marginTop: 20, borderBottom: "1px solid #e5e7eb" }}>
          {[["mentions", "Scraped Mentions"], ["compare", "API vs Scraper"]].map(([key, label]) => (
            <button key={key} onClick={() => setView(key)}
                    style={{
                      padding: "10px 16px", border: "none", background: "none",
                      cursor: "pointer", fontWeight: view === key ? 700 : 400,
                      color: view === key ? "#7c3aed" : "#6b7280",
                      borderBottom: view === key ? "2px solid #7c3aed" : "2px solid transparent"
                    }}>
              {label}
            </button>
          ))}
        </div>
      </header>

      <main>
        {view === "mentions" && <ScraperMentionsView />}
        {view === "compare" && <CompareView />}
      </main>
    </div>
  )
}
