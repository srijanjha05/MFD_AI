"use client"

import { useEffect, useState, useCallback } from "react"
import {
  BarChart, Bar, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, LineChart, Line
} from "recharts"
import Button from "@/components/ui/Button"
import { RefreshCw, Download, Lightbulb, ThumbsUp, ExternalLink } from "lucide-react"
import { jsPDF } from "jspdf"

const SA_API = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api") + "/sa"

const CHART_GRID = "#1e3a52"
const CHART_TICK = "#a0b4c8"
const TOOLTIP_STYLE = { background: "#162d45", border: "1px solid #1e3a52", borderRadius: 8, color: "#fff", fontSize: 12 }

// ── SA Components ─────────────────────────────────────────────────────────────

const COLORS = {
  positive: { bg: "bg-emerald-500/20", text: "text-emerald-400", border: "border-emerald-500/30", bar: "#34d399" },
  negative: { bg: "bg-red-500/20",     text: "text-red-400",     border: "border-red-500/30",     bar: "#f87171" },
  neutral:  { bg: "bg-slate-500/20",   text: "text-slate-400",   border: "border-slate-500/30",   bar: "#94a3b8" },
  mixed:    { bg: "bg-purple-500/20",  text: "text-purple-400",  border: "border-purple-500/30",  bar: "#c084fc" },
}

const ENTITY_COLORS = {
  "Compoundexpress": "#00c5b0",
  "Investwell":      "#60a5fa",
  "RedVision":       "#38bdf8",
  "Wylth":           "#e879f9",
}

const ENTITY_NAMES = ["Compoundexpress", "Investwell", "RedVision", "Wylth"]
const SENTIMENTS = ["positive", "negative", "neutral", "mixed"]

function SentimentBadge({ sentiment }) {
  const c = COLORS[sentiment] || COLORS.neutral
  return (
    <span className={`${c.bg} ${c.text} border ${c.border} px-2.5 py-0.5 rounded-full text-xs font-semibold capitalize`}>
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
    <div className="flex h-2.5 rounded-md overflow-hidden w-full gap-px">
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
      <div className="bg-ce-card border border-ce-border rounded-xl p-5 opacity-55">
        <div className="flex items-center gap-2.5">
          <span className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ background: ENTITY_COLORS[entity] || "#5a7a94" }} />
          <h3 className="text-white text-[15px] font-semibold m-0">{entity}</h3>
        </div>
        <p className="text-ce-subtle mt-2 text-[13px]">No data collected yet</p>
      </div>
    )
  }

  const dom = dominantSentiment(summary)
  const borderColor = COLORS[dom]?.bar || "#5a7a94"
  const topPhrase = (summary.top_key_phrases || [])[0]?.phrase

  const narrative = summary.ai_narrative
    ? (summary.ai_narrative.length > 120
        ? summary.ai_narrative.slice(0, 117) + "…"
        : summary.ai_narrative)
    : null

  return (
    <div className="bg-ce-card rounded-xl p-4 flex flex-col gap-2.5 hover:shadow-card-hover transition-all" style={{ border: `2px solid ${borderColor}` }}>
      <div className="flex justify-between items-center">
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ background: ENTITY_COLORS[entity] || "#5a7a94" }} />
          <h3 className="text-white text-[15px] font-semibold m-0">{entity}</h3>
        </div>
        <div className="flex items-center gap-1.5">
          <SentimentBadge sentiment={dom} />
          <div className="text-right">
            <div className="text-xs text-white font-semibold">{summary.all_time_total ?? summary.total_mentions} mentions</div>
            <div className="text-[11px] text-ce-subtle">{summary.total_mentions} this week</div>
          </div>
        </div>
      </div>

      <SentimentBar summary={summary} />

      <div className="flex gap-3 flex-wrap">
        <span className="text-xs font-semibold text-emerald-400">{summary.positive_pct}% pos</span>
        <span className="text-xs font-semibold text-red-400">{summary.negative_pct}% neg</span>
        <span className="text-xs text-slate-400">{summary.neutral_pct}% neutral</span>
        <span className="text-xs text-purple-400">{summary.mixed_pct}% mixed</span>
      </div>

      {narrative && (
        <p className="text-xs text-ce-muted m-0 leading-relaxed pl-2" style={{ borderLeft: `3px solid ${borderColor}` }}>
          {narrative}
        </p>
      )}

      {!narrative && topPhrase && (
        <p className="text-xs text-ce-muted m-0 italic">"{topPhrase}"</p>
      )}
    </div>
  )
}

function TrendChart() {
  const [entity, setEntity] = useState("Compoundexpress")
  const [trend, setTrend] = useState(null)

  useEffect(() => {
    fetch(`${SA_API}/sentiment/trend?entity=${entity}&weeks=4`)
      .then(r => r.json())
      .then(setTrend)
      .catch(() => setTrend({ weeks: [] }))
  }, [entity])

  return (
    <div className="mt-8 pt-6 border-t border-ce-border">
      <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
        <h3 className="text-white font-semibold text-base m-0">Sentiment Trend (4 weeks)</h3>
        <select value={entity} onChange={e => setEntity(e.target.value)}
                className="rounded-lg border border-ce-border bg-ce-elevated px-3 py-1.5 text-sm text-white focus:outline-none focus:ring-1 focus:ring-ce-teal focus:border-ce-teal">
          {ENTITY_NAMES.map(n => <option key={n} value={n}>{n}</option>)}
        </select>
      </div>

      {!trend && <p className="text-ce-subtle">Loading...</p>}
      {trend && trend.weeks.length === 0 && <p className="text-ce-subtle">No trend data yet.</p>}

      {trend && trend.weeks.length > 0 && (
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={trend.weeks}>
            <CartesianGrid strokeDasharray="3 3" stroke={CHART_GRID} />
            <XAxis dataKey="week_start" tick={{ fill: CHART_TICK, fontSize: 12 }} stroke={CHART_GRID} />
            <YAxis tick={{ fill: CHART_TICK, fontSize: 12 }} stroke={CHART_GRID} />
            <Tooltip contentStyle={TOOLTIP_STYLE} />
            <Legend wrapperStyle={{ color: CHART_TICK, fontSize: 12 }} />
            <Line type="monotone" dataKey="positive_pct" name="Positive %" stroke={COLORS.positive.bar} strokeWidth={2} />
            <Line type="monotone" dataKey="negative_pct" name="Negative %" stroke={COLORS.negative.bar} strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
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

  const selectClass = "rounded-lg border border-ce-border bg-ce-elevated px-3 py-1.5 text-sm text-white focus:outline-none focus:ring-1 focus:ring-ce-teal focus:border-ce-teal"

  return (
    <div>
      <div className="flex items-center gap-3 mb-4 flex-wrap">
        <span className="text-[13px] text-ce-muted font-semibold">Filter by platform:</span>
        <select value={platform} onChange={e => setOverviewPlatform(e.target.value)} className={selectClass}>
          <option value="">All platforms</option>
          {platforms.map(p => <option key={p} value={p}>{p}</option>)}
        </select>
        {platform && (
          <button onClick={() => setOverviewPlatform("")}
                  className="px-2.5 py-1 rounded-lg border border-ce-border text-ce-muted hover:text-white text-xs">
            Clear
          </button>
        )}
        {platform && (
          <span className="text-xs text-ce-muted bg-ce-elevated px-2.5 py-1 rounded-lg">
            Showing live stats for: <strong className="text-white">{platform}</strong>
          </span>
        )}
      </div>

      {!overview && <p className="text-ce-subtle">Loading...</p>}
      {overview && (
        <div className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))" }}>
          {overview.entities.map(e => (
            <EntityCard key={e.entity} entity={e.entity} hasData={e.has_data} summary={e.summary} />
          ))}
        </div>
      )}

      <TrendChart />
    </div>
  )
}

function CompareView({ compare }) {
  if (!compare) return <p className="text-ce-subtle">Loading...</p>
  const data = compare.comparison

  return (
    <div>
      <h3 className="text-white font-semibold text-base mb-3">Total Mentions (Share of Voice)</h3>
      <ResponsiveContainer width="100%" height={300}>
        <BarChart data={data} layout="vertical" margin={{ left: 20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={CHART_GRID} />
          <XAxis type="number" tick={{ fill: CHART_TICK, fontSize: 12 }} stroke={CHART_GRID} />
          <YAxis type="category" dataKey="entity" width={130} tick={{ fill: CHART_TICK, fontSize: 12 }} stroke={CHART_GRID} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Bar dataKey="total_mentions" radius={[0, 4, 4, 0]}>
            {data.map((d, i) => (
              <Cell key={i} fill={ENTITY_COLORS[d.entity] || "#5a7a94"} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>

      <h3 className="text-white font-semibold text-base mt-8 mb-3">Sentiment Breakdown by Company</h3>
      <ResponsiveContainer width="100%" height={320}>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke={CHART_GRID} />
          <XAxis dataKey="entity" tick={{ fill: CHART_TICK, fontSize: 11 }} stroke={CHART_GRID} />
          <YAxis tick={{ fill: CHART_TICK, fontSize: 12 }} stroke={CHART_GRID} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Legend wrapperStyle={{ color: CHART_TICK, fontSize: 12 }} />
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
    <p className="text-xs text-ce-subtle mb-4">
      Data sourced from {formatDate(range.earliest_collected_at)} to {formatDate(range.latest_collected_at)}
    </p>
  )
}

const PDF_SENTIMENT_RGB = {
  positive: [52, 211, 153],
  negative: [248, 113, 113],
  neutral:  [148, 163, 184],
  mixed:    [192, 132, 252],
}
const PDF_ENTITY_RGB = {
  "Compoundexpress": [0, 197, 176],
  "Investwell":      [96, 165, 250],
  "RedVision":       [56, 189, 248],
  "Wylth":           [232, 121, 249],
}
const PDF_BRAND_RGB = [0, 197, 176]
const PDF_AMBER_RGB = [217, 119, 6]
const PDF_LINK_RGB = [37, 99, 235]

function downloadMentionsPdf(mentions) {
  const doc = new jsPDF({ unit: "pt", format: "a4" })
  const pageWidth = doc.internal.pageSize.getWidth()
  const pageHeight = doc.internal.pageSize.getHeight()
  const margin = 44
  const maxWidth = pageWidth - margin * 2
  const footerReserve = 28
  let y

  function drawHeaderBand() {
    doc.setFillColor(...PDF_BRAND_RGB)
    doc.rect(0, 0, pageWidth, 64, "F")
    doc.setTextColor(255, 255, 255)
    doc.setFontSize(16)
    doc.setFont(undefined, "bold")
    doc.text("Competitive Intelligence — Selected Mentions", margin, 32)
    doc.setFontSize(9.5)
    doc.setFont(undefined, "normal")
    doc.text(
      `Exported ${new Date().toLocaleString()}  ·  ${mentions.length} mention${mentions.length !== 1 ? "s" : ""}`,
      margin, 49
    )
    doc.setTextColor(0)
    y = 92
  }

  function drawContinuationAccent() {
    doc.setFillColor(...PDF_BRAND_RGB)
    doc.rect(0, 0, pageWidth, 5, "F")
    y = margin
  }

  function newPage() {
    doc.addPage()
    drawContinuationAccent()
  }

  function ensureSpace(height) {
    if (y + height > pageHeight - footerReserve) newPage()
  }

  function pill(text, x, yPos, rgb, textRgb = [255, 255, 255]) {
    doc.setFontSize(8)
    doc.setFont(undefined, "bold")
    const w = doc.getTextWidth(text) + 12
    doc.setFillColor(...rgb)
    doc.roundedRect(x, yPos - 10, w, 14, 7, 7, "F")
    doc.setTextColor(...textRgb)
    doc.text(text, x + 6, yPos)
    doc.setTextColor(0)
    doc.setFont(undefined, "normal")
    return w
  }

  drawHeaderBand()

  mentions.forEach((m, i) => {
    ensureSpace(40)

    // Card top divider + index
    doc.setDrawColor(226, 232, 240)
    doc.setLineWidth(0.75)
    doc.line(margin, y, pageWidth - margin, y)
    y += 18

    doc.setFontSize(9)
    doc.setTextColor(150)
    doc.setFont(undefined, "normal")
    doc.text(`${i + 1}`, margin, y)
    doc.setTextColor(0)

    // Entity name (colored) + sentiment/intensity pills, all on one row
    const entityRgb = PDF_ENTITY_RGB[m.entity] || [90, 122, 148]
    doc.setFontSize(12.5)
    doc.setFont(undefined, "bold")
    doc.setTextColor(...entityRgb)
    doc.text(m.entity, margin + 16, y)
    const entityWidth = doc.getTextWidth(m.entity)
    doc.setTextColor(0)
    doc.setFont(undefined, "normal")

    let pillX = margin + 16 + entityWidth + 10
    pillX += pill(m.sentiment.toUpperCase(), pillX, y, PDF_SENTIMENT_RGB[m.sentiment] || [148, 163, 184]) + 6
    if (m.is_first_party) {
      pillX += pill("FIRST-PARTY", pillX, y, PDF_AMBER_RGB) + 6
    }
    y += 16

    // Meta line
    doc.setFontSize(8.5)
    doc.setTextColor(120)
    const meta = [m.platform, m.source, m.publication_name, m.intensity,
      formatDate(m.published_at) || (m.collected_at ? `${formatDate(m.collected_at)} (collected)` : null)]
      .filter(Boolean).join("   ·   ")
    if (meta) {
      const metaLines = doc.splitTextToSize(meta, maxWidth - 16)
      ensureSpace(metaLines.length * 11)
      doc.text(metaLines, margin + 16, y)
      y += metaLines.length * 11 + 6
    }
    doc.setTextColor(0)

    // Key phrase, boxed
    if (m.key_phrase) {
      doc.setFontSize(9.5)
      doc.setFont(undefined, "italic")
      const phraseLines = doc.splitTextToSize(`"${m.key_phrase}"`, maxWidth - 32)
      const boxHeight = phraseLines.length * 12 + 12
      ensureSpace(boxHeight + 8)
      doc.setFillColor(243, 246, 249)
      doc.roundedRect(margin + 16, y - 9, maxWidth - 16, boxHeight, 4, 4, "F")
      doc.setTextColor(60, 90, 110)
      doc.text(phraseLines, margin + 24, y)
      doc.setTextColor(0)
      doc.setFont(undefined, "normal")
      y += boxHeight + 6
    }

    // Body snippet
    if (m.raw_text) {
      doc.setFontSize(9.5)
      const bodyLines = doc.splitTextToSize(m.raw_text, maxWidth - 16)
      ensureSpace(bodyLines.length * 12)
      doc.setTextColor(40)
      doc.text(bodyLines, margin + 16, y)
      doc.setTextColor(0)
      y += bodyLines.length * 12 + 6
    }

    // Source link
    if (m.source_url) {
      doc.setFontSize(8.5)
      const urlLines = doc.splitTextToSize(m.source_url, maxWidth - 16)
      ensureSpace(urlLines.length * 11)
      doc.setTextColor(...PDF_LINK_RGB)
      doc.textWithLink(urlLines[0], margin + 16, y, { url: m.source_url })
      doc.setTextColor(0)
      y += urlLines.length * 11
    }

    y += 20
  })

  // Footer: page numbers on every page
  const totalPages = doc.internal.getNumberOfPages()
  for (let p = 1; p <= totalPages; p++) {
    doc.setPage(p)
    doc.setFontSize(8)
    doc.setTextColor(150)
    doc.text("Compoundexpress — Competitive Intelligence", margin, pageHeight - 16)
    doc.text(`Page ${p} of ${totalPages}`, pageWidth - margin, pageHeight - 16, { align: "right" })
    doc.setTextColor(0)
  }

  doc.save(`mentions-export-${new Date().toISOString().slice(0, 10)}.pdf`)
}

function MentionCard({ m, selected, onToggle }) {
  return (
    <div className={`bg-ce-card border rounded-xl p-3.5 hover:shadow-card-hover transition-all flex gap-3 ${selected ? "border-ce-teal" : "border-ce-border"}`}>
      <input
        type="checkbox"
        checked={!!selected}
        onChange={() => onToggle(m.id)}
        className="mt-1 flex-shrink-0 w-4 h-4 accent-[#00c5b0] cursor-pointer"
      />
      <div className="flex-1 min-w-0">
      <div className="flex gap-2 items-center mb-1.5 flex-wrap">
        <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold" style={{ background: "rgba(0,197,176,0.12)", color: ENTITY_COLORS[m.entity] || "#a0b4c8" }}>
          {m.entity}
        </span>
        <SentimentBadge sentiment={m.sentiment} />
        {m.is_first_party && (
          <span title="Published by the company itself" className="bg-amber-500/20 text-amber-400 border border-amber-500/30 px-2.5 py-0.5 rounded-full text-[11px] font-bold">
            First-party
          </span>
        )}
        <span className="text-xs text-ce-muted">{m.intensity}</span>
        <span className="text-xs text-ce-subtle">· {m.source}</span>
        {m.publication_name && <span className="text-xs text-ce-subtle">· {m.publication_name}</span>}
        <span className={`text-xs ${m.published_at ? "text-ce-subtle" : "text-amber-400"}`}>
          · {m.published_at
            ? formatDate(m.published_at)
            : m.collected_at
              ? `${formatDate(m.collected_at)} (collected)`
              : "No date"}
        </span>
      </div>
      {m.key_phrase && (
        <p className="text-[13px] italic text-ce-muted my-1">"{m.key_phrase}"</p>
      )}
      <p className="text-[13px] text-ce-muted my-1">
        {(m.raw_text || "").slice(0, 220)}{(m.raw_text || "").length > 220 ? "..." : ""}
      </p>
      {m.source_url && (
        <a href={m.source_url} target="_blank" rel="noopener noreferrer" className="text-xs text-ce-teal hover:underline">
          {m.source_url}
        </a>
      )}
      </div>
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
  const [selectedIds, setSelectedIds] = useState(new Set())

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
      .then(d => { setMentions(d.mentions); setSelectedIds(new Set()) })
      .catch(() => setMentions([]))
  }, [entity, sentiment, platform, hideDomain, hideFirstParty, dateFrom, dateTo, dateField])

  function toggleSelected(id) {
    setSelectedIds(prev => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  const selectedMentions = (mentions || []).filter(m => selectedIds.has(m.id))

  const grouped = {}
  for (const m of mentions || []) {
    const key = m.platform || "Other"
    if (!grouped[key]) grouped[key] = []
    grouped[key].push(m)
  }
  const groupKeys = Object.keys(grouped).sort((a, b) => grouped[b].length - grouped[a].length)

  const pillClass = (active) => `px-3 py-1.5 rounded-lg text-xs cursor-pointer border ${
    active ? "bg-ce-teal/20 text-ce-teal border-ce-teal/50 font-bold" : "bg-ce-elevated text-ce-muted border-ce-border font-normal"
  }`
  const inputClass = "rounded-lg border border-ce-border bg-ce-elevated px-2.5 py-2 text-sm text-white placeholder-ce-subtle focus:outline-none focus:ring-1 focus:ring-ce-teal focus:border-ce-teal"

  return (
    <div>
      <DateRangeBanner />

      {/* Date filters */}
      <div className="bg-ce-card border border-ce-border rounded-xl p-3.5 mb-4 flex flex-col gap-2.5">
        <div className="flex gap-2 items-center flex-wrap">
          <span className="text-xs text-ce-subtle">Filter by:</span>
          {[["published_at", "Published date"], ["collected_at", "Collection date"]].map(([val, label]) => (
            <button key={val} onClick={() => setDateField(val)} className={pillClass(dateField === val)}>
              {label}
            </button>
          ))}
        </div>
        <div className="flex gap-2 flex-wrap">
          <span className="text-xs text-ce-subtle self-center">Quick:</span>
          {[
            ["Today",     isoToday(),      isoToday()     ],
            ["Yesterday", isoNDaysAgo(1),  isoNDaysAgo(1) ],
            ["Last 7d",   isoNDaysAgo(7),  isoToday()     ],
            ["Last 30d",  isoNDaysAgo(30), isoToday()     ],
          ].map(([label, from, to]) => (
            <button key={label} onClick={() => { setDateFrom(from); setDateTo(to) }}
                    className={pillClass(dateFrom === from && dateTo === to)}>
              {label}
            </button>
          ))}
        </div>
        <div className="flex gap-3 items-center flex-wrap">
          <label className="text-[13px] text-ce-muted flex items-center gap-1.5">
            From: <input type="date" value={dateFrom} onChange={e => setDateFrom(e.target.value)} className={inputClass} />
          </label>
          <label className="text-[13px] text-ce-muted flex items-center gap-1.5">
            To: <input type="date" value={dateTo} onChange={e => setDateTo(e.target.value)} className={inputClass} />
          </label>
        </div>
      </div>

      {/* Existing filters */}
      <div className="flex gap-3 mb-4 items-center flex-wrap">
        <select value={entity} onChange={e => setEntity(e.target.value)} className={inputClass}>
          <option value="">All entities</option>
          {ENTITY_NAMES.map(n => <option key={n} value={n}>{n}</option>)}
        </select>
        <select value={platform} onChange={e => setPlatform(e.target.value)} className={inputClass}>
          <option value="">All platforms</option>
          {platforms.map(p => <option key={p} value={p}>{p}</option>)}
        </select>
        {SENTIMENTS.map(s => (
          <button key={s} onClick={() => setSentiment(sentiment === s ? null : s)}
                  className={`px-3 py-1.5 rounded-lg cursor-pointer capitalize text-sm border ${
                    sentiment === s
                      ? `${COLORS[s].bg} ${COLORS[s].text} ${COLORS[s].border} font-bold`
                      : "border-ce-border text-ce-muted font-normal"
                  }`}>
            {s}
          </button>
        ))}
        <input type="text" value={hideDomain} onChange={e => setHideDomain(e.target.value)}
               placeholder="Hide domain (e.g. compoundexpress.com)"
               className={`${inputClass} min-w-[220px]`} />
        {hideDomain && (
          <button onClick={() => setHideDomain("")}
                  className="px-2.5 py-1.5 rounded-lg border border-ce-border text-ce-muted hover:text-white text-xs">
            Clear
          </button>
        )}
        <label className="flex items-center gap-1.5 text-[13px] text-ce-muted cursor-pointer">
          <input type="checkbox" checked={hideFirstParty} onChange={e => setHideFirstParty(e.target.checked)} />
          Hide first-party
        </label>
      </div>

      {mentions === null && <p className="text-ce-subtle">Loading...</p>}
      {mentions !== null && mentions.length === 0 && <p className="text-ce-subtle">No mentions found.</p>}
      {mentions !== null && mentions.length > 0 && (
        <div className="flex items-center justify-between flex-wrap gap-2 mb-3">
          <p className="m-0 text-[13px] text-ce-muted">
            Showing <strong className="text-white">{mentions.length}</strong> mention{mentions.length !== 1 ? "s" : ""}
            {" · "}{dateField === "published_at" ? "published" : "collected"} {dateFrom} → {dateTo}
          </p>
          <div className="flex items-center gap-2">
            {selectedIds.size > 0 && (
              <>
                <span className="text-xs text-ce-muted">{selectedIds.size} selected</span>
                <button onClick={() => setSelectedIds(new Set())}
                        className="px-2.5 py-1 rounded-lg border border-ce-border text-ce-muted hover:text-white text-xs">
                  Clear
                </button>
              </>
            )}
            <button onClick={() => setSelectedIds(new Set(mentions.map(m => m.id)))}
                    className="px-2.5 py-1 rounded-lg border border-ce-border text-ce-muted hover:text-white text-xs">
              Select all
            </button>
            <Button
              onClick={() => downloadMentionsPdf(selectedMentions)}
              disabled={selectedMentions.length === 0}
              variant="primary"
              size="sm"
              icon={Download}
            >
              Download PDF ({selectedMentions.length})
            </Button>
          </div>
        </div>
      )}

      <div className="flex flex-col gap-5">
        {groupKeys.map(key => (
          <div key={key}>
            <h4 className="flex items-center gap-2 mb-2 text-[13px] font-bold text-ce-muted">
              {key}
              <span className="text-[11px] font-semibold text-ce-subtle bg-ce-elevated px-2 py-0.5 rounded-full">
                {grouped[key].length}
              </span>
            </h4>
            <div className="flex flex-col gap-2.5">
              {grouped[key].map(m => (
                <MentionCard key={m.id} m={m} selected={selectedIds.has(m.id)} onToggle={toggleSelected} />
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

function EvidenceLinks({ evidence }) {
  if (!evidence || evidence.length === 0) return null
  return (
    <div className="flex flex-wrap gap-1.5 mt-2">
      {evidence.map((e, i) => (
        <a
          key={i}
          href={e.source_url}
          target="_blank"
          rel="noopener noreferrer"
          title={e.quote}
          className="inline-flex items-center gap-1 text-[11px] text-ce-teal hover:underline bg-ce-card border border-ce-border rounded-full px-2 py-0.5"
        >
          <ExternalLink size={10} />
          {e.platform || "Source"} {i + 1}
        </a>
      ))}
    </div>
  )
}

function InsightsRefreshBar({ generatedAt, cached, onRefresh, refreshing }) {
  return (
    <div className="flex items-center justify-between flex-wrap gap-2 mb-5">
      <p className="text-ce-muted text-sm m-0">
        {generatedAt && (
          <>
            {cached ? "Cached" : "Generated"} {new Date(generatedAt).toLocaleString()}
          </>
        )}
      </p>
      <Button onClick={onRefresh} disabled={refreshing} loading={refreshing} variant="secondary" size="sm" icon={RefreshCw}>
        {refreshing ? "Refreshing…" : "Refresh analysis"}
      </Button>
    </div>
  )
}

function OpportunitiesView() {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [refreshing, setRefreshing] = useState(false)

  const load = useCallback((refresh = false) => {
    if (refresh) setRefreshing(true)
    fetch(`${SA_API}/insights/opportunities${refresh ? "?refresh=true" : ""}`)
      .then(r => r.json())
      .then(setData)
      .catch(e => setError(e.message))
      .finally(() => setRefreshing(false))
  }, [])

  useEffect(() => { load(false) }, [load])

  if (error) return <p className="text-red-400">Error: {error}</p>
  if (!data) return (
    <div className="py-10 text-center text-ce-subtle">
      <p className="m-0">Analyzing negative/mixed mentions for RedVision and Investwell…</p>
      <p className="mt-1 text-xs">This may take a few seconds</p>
    </div>
  )

  const generatedAt = data.competitors?.[0]?.generated_at
  const cached = data.competitors?.[0]?.cached
  const windowDays = data.competitors?.[0]?.window_days

  return (
    <div>
      <p className="text-ce-muted text-sm mb-2">
        Top complaint themes drawn from real negative/mixed-sentiment mentions of each competitor
        {windowDays ? ` from the last ${windowDays} days` : ""}, paired with a concrete opportunity for
        Compoundexpress to close that gap.
      </p>
      <InsightsRefreshBar generatedAt={generatedAt} cached={cached} refreshing={refreshing} onRefresh={() => load(true)} />
      <div className="flex flex-col gap-6">
        {data.competitors.map(c => (
          <div key={c.entity} className="bg-ce-card rounded-2xl p-5" style={{ border: `2px solid ${ENTITY_COLORS[c.entity] || "#1e3a52"}` }}>
            <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
              <div className="flex items-center gap-2.5">
                <span className="w-3 h-3 rounded-full flex-shrink-0" style={{ background: ENTITY_COLORS[c.entity] || "#5a7a94" }} />
                <h3 className="text-white text-[17px] font-semibold m-0">{c.entity}</h3>
              </div>
              <span className="text-[11px] text-ce-subtle bg-ce-elevated px-2 py-1 rounded-lg">
                {c.analyzed_mentions} negative/mixed mention{c.analyzed_mentions !== 1 ? "s" : ""} analyzed
              </span>
            </div>

            {(!c.themes || c.themes.length === 0) && (
              <p className="text-ce-subtle text-sm">Not enough negative/mixed mentions collected yet for {c.entity}.</p>
            )}

            <div className="flex flex-col gap-3">
              {(c.themes || []).map((t, i) => (
                <div key={i} className="grid gap-3 bg-ce-elevated rounded-xl p-3.5" style={{ gridTemplateColumns: "1fr 1fr" }}>
                  <div className="pr-3 border-r border-ce-border">
                    <p className="text-xs font-bold text-red-400 uppercase tracking-wide mb-1">{t.issue}</p>
                    <p className="text-[13px] text-ce-muted leading-relaxed m-0">{t.detail}</p>
                    <EvidenceLinks evidence={t.evidence} />
                  </div>
                  <div className="flex gap-2">
                    <Lightbulb size={15} className="text-ce-teal flex-shrink-0 mt-0.5" />
                    <div>
                      <p className="text-xs font-bold text-ce-teal uppercase tracking-wide mb-1">Opportunity for CE</p>
                      <p className="text-[13px] text-ce-muted leading-relaxed m-0">{t.opportunity_for_ce}</p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

function PraisePatternsView() {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [refreshing, setRefreshing] = useState(false)

  const load = useCallback((refresh = false) => {
    if (refresh) setRefreshing(true)
    fetch(`${SA_API}/insights/praise-patterns${refresh ? "?refresh=true" : ""}`)
      .then(r => r.json())
      .then(setData)
      .catch(e => setError(e.message))
      .finally(() => setRefreshing(false))
  }, [])

  useEffect(() => { load(false) }, [load])

  if (error) return <p className="text-red-400">Error: {error}</p>
  if (!data) return (
    <div className="py-10 text-center text-ce-subtle">
      <p className="m-0">Analyzing positive mentions for all monitored companies…</p>
      <p className="mt-1 text-xs">This may take a few seconds</p>
    </div>
  )

  const generatedAt = data.entities?.[0]?.generated_at
  const cached = data.entities?.[0]?.cached

  return (
    <div>
      <p className="text-ce-muted text-sm mb-2">
        Categories of praise pulled from real positive-sentiment mentions — what each company is actually
        being liked for, and why.
      </p>
      <InsightsRefreshBar generatedAt={generatedAt} cached={cached} refreshing={refreshing} onRefresh={() => load(true)} />
      <div className="flex flex-col gap-6">
        {data.entities.map(e => (
          <div key={e.entity} className="bg-ce-card rounded-2xl p-5" style={{ border: `2px solid ${ENTITY_COLORS[e.entity] || "#1e3a52"}` }}>
            <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
              <div className="flex items-center gap-2.5">
                <span className="w-3 h-3 rounded-full flex-shrink-0" style={{ background: ENTITY_COLORS[e.entity] || "#5a7a94" }} />
                <h3 className="text-white text-[17px] font-semibold m-0">{e.entity}</h3>
              </div>
              <span className="text-[11px] text-ce-subtle bg-ce-elevated px-2 py-1 rounded-lg">
                {e.analyzed_mentions} positive mention{e.analyzed_mentions !== 1 ? "s" : ""} analyzed
              </span>
            </div>

            {(!e.categories || e.categories.length === 0) && (
              <p className="text-ce-subtle text-sm">Not enough positive mentions collected yet for {e.entity}.</p>
            )}

            <div className="grid gap-3" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))" }}>
              {(e.categories || []).map((cat, i) => (
                <div key={i} className="bg-ce-elevated rounded-xl p-3.5 flex gap-2">
                  <ThumbsUp size={15} className="text-emerald-400 flex-shrink-0 mt-0.5" />
                  <div>
                    <p className="text-xs font-bold text-emerald-400 uppercase tracking-wide mb-1">{cat.category}</p>
                    <p className="text-[13px] text-ce-muted leading-relaxed m-0">{cat.detail}</p>
                    <EvidenceLinks evidence={cat.evidence} />
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

const WHATSNEW_WIDENED_KEY = "whatsnew_widened_entities"

function getWidenedEntities() {
  try {
    return new Set(JSON.parse(localStorage.getItem(WHATSNEW_WIDENED_KEY) || "[]"))
  } catch {
    return new Set()
  }
}

function saveWidenedEntities(set) {
  localStorage.setItem(WHATSNEW_WIDENED_KEY, JSON.stringify([...set]))
}

function WhatsNewView() {
  const [digests, setDigests] = useState(null)
  const [selectedEntity, setSelectedEntity] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [emailStatus, setEmailStatus] = useState(null) // null | "sending" | "sent" | "error"
  const [emailTo, setEmailTo] = useState("")
  const [expandingEntity, setExpandingEntity] = useState(null)

  useEffect(() => {
    setLoading(true)
    setError(null)
    fetch(`${SA_API}/news/digest`)
      .then(r => r.json())
      .then(data => {
        setDigests(data.digests || [])
        setLoading(false)
        // Re-apply any entity the user previously chose to widen — persisted
        // across reloads so it doesn't reset before every demo.
        getWidenedEntities().forEach(entity => showOlderUpdates(entity, false))
      })
      .catch(e => {
        setError(e.message)
        setLoading(false)
      })
  }, [])

  function showOlderUpdates(entity, persist = true) {
    setExpandingEntity(entity)
    fetch(`${SA_API}/news/digest?entity=${encodeURIComponent(entity)}&days=180`)
      .then(r => r.json())
      .then(data => {
        const updated = (data.digests || [])[0]
        if (updated) {
          setDigests(prev => prev.map(d => d.entity === entity ? updated : d))
        }
        if (persist) {
          const widened = getWidenedEntities()
          widened.add(entity)
          saveWidenedEntities(widened)
        }
      })
      .finally(() => setExpandingEntity(null))
  }

  function resetToDefaultWindow(entity) {
    const widened = getWidenedEntities()
    widened.delete(entity)
    saveWidenedEntities(widened)
    setExpandingEntity(entity)
    fetch(`${SA_API}/news/digest?entity=${encodeURIComponent(entity)}`)
      .then(r => r.json())
      .then(data => {
        const updated = (data.digests || [])[0]
        if (updated) setDigests(prev => prev.map(d => d.entity === entity ? updated : d))
      })
      .finally(() => setExpandingEntity(null))
  }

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
    <div className="py-10 text-center text-ce-subtle">
      <p className="m-0">Generating AI articles…</p>
      <p className="mt-1 text-xs">This may take 10-15 seconds on first load</p>
    </div>
  )
  if (error) return <p className="text-red-400">Error: {error}</p>

  const filteredDigests = selectedEntity
    ? (digests || []).filter(d => d.entity === selectedEntity)
    : digests || []

  const totalSources = (digests || []).reduce((s, d) => s + (d.sources_count || 0), 0)

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between mb-5 flex-wrap gap-3">
        <div>
          <h2 className="text-white text-lg font-semibold m-0">What&apos;s New</h2>
          <p className="mt-1 text-[13px] text-ce-muted">
            AI-written intelligence briefs from {totalSources} sources · company blogs, LinkedIn posts, news articles
          </p>
        </div>
        <div className="flex gap-2 flex-wrap items-center">
          <button
            onClick={() => setSelectedEntity(null)}
            className={`px-3.5 py-1.5 rounded-lg text-[13px] border ${
              selectedEntity === null ? "border-ce-teal bg-ce-teal/10 text-ce-teal font-bold" : "border-ce-border text-ce-muted font-normal"
            }`}
          >All</button>
          {ENTITY_NAMES.map(n => (
            <button key={n} onClick={() => setSelectedEntity(selectedEntity === n ? null : n)}
              className="px-3.5 py-1.5 rounded-lg text-[13px] border"
              style={{
                borderColor: selectedEntity === n ? ENTITY_COLORS[n] : "#1e3a52",
                background: selectedEntity === n ? "rgba(0,197,176,0.08)" : "transparent",
                color: selectedEntity === n ? ENTITY_COLORS[n] : "#a0b4c8",
                fontWeight: selectedEntity === n ? 700 : 400,
              }}
            >{n}</button>
          ))}
          <div className="w-px h-7 bg-ce-border mx-1" />
          <input
            type="email"
            placeholder="Recipient email"
            value={emailTo}
            onChange={e => setEmailTo(e.target.value)}
            onKeyDown={e => e.key === "Enter" && sendEmail()}
            className="px-2.5 py-1.5 rounded-lg border border-ce-border bg-ce-elevated text-white placeholder-ce-subtle text-[13px] w-[200px] outline-none focus:ring-1 focus:ring-ce-teal focus:border-ce-teal"
          />
          <Button
            onClick={sendEmail}
            disabled={emailStatus === "sending" || !emailTo.trim()}
            loading={emailStatus === "sending"}
            variant={emailStatus === "sent" ? "primary" : emailStatus === "error" ? "danger" : "secondary"}
            size="sm"
          >
            {emailStatus === "sending" ? "Sending…" : emailStatus === "sent" ? "Sent!" : emailStatus === "error" ? "Failed" : "Send"}
          </Button>
        </div>
      </div>

      {/* Entity article cards */}
      <div className="flex flex-col gap-6">
        {filteredDigests.map(d => (
          <div key={d.entity} className="bg-ce-card rounded-2xl p-6" style={{ border: `2px solid ${ENTITY_COLORS[d.entity] || "#1e3a52"}` }}>
            {/* Card header */}
            <div className="flex items-start justify-between gap-3 mb-4 flex-wrap">
              <div className="flex items-center gap-2.5">
                <span className="w-3 h-3 rounded-full flex-shrink-0" style={{ background: ENTITY_COLORS[d.entity] || "#5a7a94" }} />
                <h3 className="text-white text-[17px] font-semibold m-0">{d.entity}</h3>
              </div>
              <div className="flex items-center gap-2">
                {d.latest_date && (
                  <span className="text-xs text-ce-muted bg-ce-elevated border border-ce-border px-2.5 py-1 rounded-lg">
                    Latest: {formatDate(d.latest_date)}
                  </span>
                )}
                {d.days > 7 && (
                  <span className="inline-flex items-center gap-1.5 text-[11px] text-amber-400 bg-amber-500/10 border border-amber-500/30 px-2 py-1 rounded-lg">
                    Includes content up to {d.days}d old
                    <button
                      onClick={() => resetToDefaultWindow(d.entity)}
                      className="text-amber-300 hover:text-white underline"
                    >
                      Reset
                    </button>
                  </span>
                )}
                <span className="text-[11px] text-ce-subtle bg-ce-elevated px-2 py-1 rounded-lg">
                  {d.sources_count} source{d.sources_count !== 1 ? "s" : ""}
                </span>
              </div>
            </div>

            {/* AI article */}
            {!d.article ? (
              <p className="text-ce-subtle text-[13px] mb-4">
                No recent news collected yet. Run collection to populate.
              </p>
            ) : (
              <div className="mb-5">
                {d.article.split("\n\n").filter(p => p.trim()).map((para, i) => (
                  <p key={i} className="mb-3 text-sm text-ce-muted leading-relaxed" dangerouslySetInnerHTML={{ __html: para.trim() }} />
                ))}
                {d.no_recent && (
                  <Button
                    onClick={() => showOlderUpdates(d.entity)}
                    disabled={expandingEntity === d.entity}
                    loading={expandingEntity === d.entity}
                    variant="secondary"
                    size="sm"
                  >
                    {expandingEntity === d.entity ? "Looking further back…" : "Show older updates"}
                  </Button>
                )}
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
    { key: "overview",      label: "Overview" },
    { key: "whatsnew",      label: "What's New" },
    { key: "compare",       label: "Compare" },
    { key: "mentions",      label: "Mentions Feed" },
    { key: "opportunities", label: "Opportunities" },
    { key: "praise",        label: "Positive Patterns" },
  ]

  return (
    <div className="max-w-[1200px] mx-auto p-6 animate-fade-in">
      <header className="mb-6">
        <div className="flex justify-between items-start flex-wrap gap-3">
          <div>
            <h1 className="text-2xl font-bold text-white m-0">Competitive Intelligence</h1>
            <p className="text-ce-muted mt-1.5 text-sm">
              Monitoring Compoundexpress · Investwell · RedVision
            </p>
            <div className="flex gap-3 mt-2">
              <a href="/daily-mentions" className="text-xs text-ce-teal hover:underline">Daily Mentions + Email →</a>
            </div>
          </div>
          <div className="text-right">
            <Button onClick={collectNow} disabled={collecting} loading={collecting} variant="primary" icon={RefreshCw}>
              {collecting ? "Collecting..." : "Collect Now"}
            </Button>
            <p className="text-xs text-ce-subtle mt-1.5">
              Last run: {status?.last_run?.started_at ? new Date(status.last_run.started_at).toLocaleString() : "never"}
            </p>
          </div>
        </div>

        <div className="flex gap-1 mt-5 bg-ce-card border border-ce-border rounded-xl p-1 w-fit flex-wrap">
          {tabs.map(t => (
            <button key={t.key} onClick={() => setView(t.key)}
                    className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                      view === t.key ? "bg-ce-teal/20 text-ce-teal border border-ce-teal/30" : "text-ce-muted hover:text-white border border-transparent"
                    }`}>
              {t.label}
            </button>
          ))}
        </div>
      </header>

      <main className="animate-fade-in">
        {view === "overview"      && <OverviewView platform={overviewPlatform} setOverviewPlatform={setOverviewPlatform} />}
        {view === "whatsnew"      && <WhatsNewView />}
        {view === "compare"       && <CompareView compare={compare} />}
        {view === "mentions"      && <MentionsView />}
        {view === "opportunities" && <OpportunitiesView />}
        {view === "praise"        && <PraisePatternsView />}
      </main>
    </div>
  )
}
