"use client"

import { useEffect, useState, useCallback } from "react"
import Button from "@/components/ui/Button"
import EmptyState from "@/components/ui/EmptyState"
import { Inbox } from "lucide-react"

const SA_API = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api") + "/sa"
const DEFAULT_EMAIL = "srijanjha2005@gmail.com"

const COLORS = {
  positive: { bg: "bg-emerald-500/20", text: "text-emerald-400", bar: "#34d399" },
  negative: { bg: "bg-red-500/20",     text: "text-red-400",     bar: "#f87171" },
  neutral:  { bg: "bg-slate-500/20",   text: "text-slate-400",   bar: "#64748b" },
  mixed:    { bg: "bg-amber-500/20",   text: "text-amber-400",   bar: "#fbbf24" },
}

const ENTITY_COLORS = {
  "Compoundexpress": "#00c5b0",
  "JezzMoney":       "#c084fc",
  "AssetPlus":       "#f472b6",
  "AdvisorKhoj":     "#fbbf24",
  "Investwell":      "#60a5fa",
  "RedVision":       "#38bdf8",
  "DSPMutualFund":   "#fb923c",
  "Wylth":           "#e879f9",
}

const ENTITY_NAMES = [
  "Compoundexpress", "JezzMoney", "AssetPlus",
  "AdvisorKhoj", "Investwell", "RedVision", "DSPMutualFund", "Wylth"
]

const ENTITY_OWN_DOMAINS = {
  "Compoundexpress": { own_domains: ["compoundexpress.com", "compoundexpress.in"], own_handles: ["compoundexpress"] },
  "JezzMoney":       { own_domains: ["jezzmoney.com"],                              own_handles: ["jezzmoney"] },
  "AssetPlus":       { own_domains: ["assetplus.in"],                               own_handles: ["assetplus", "assetplusmf"] },
  "AdvisorKhoj":     { own_domains: ["advisorkhoj.com"],                            own_handles: ["advisorkhoj"] },
  "Investwell":      { own_domains: ["investwellonline.com"],                       own_handles: ["investwell", "investwellsoftware", "mint-by-investwell"] },
  "RedVision":       { own_domains: ["redvisiontechnologies.com"],                  own_handles: ["redvisiontechnologies", "redvision"] },
  "DSPMutualFund":   { own_domains: ["dspim.com", "dspblackrock.com"],              own_handles: ["dspim", "dspmutualfund", "dsp_mf"] },
  "Wylth":           { own_domains: ["wylth.com", "studio.wylth.com", "crm.wylth.com"], own_handles: ["wylth"] },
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
    <span className={`${c.bg} ${c.text} px-2 py-0.5 rounded-full text-[11px] font-semibold capitalize`}>
      {sentiment}
    </span>
  )
}

function FirstPartyBadge() {
  return (
    <span className="bg-amber-500/20 text-amber-400 border border-amber-500/40 px-1.5 py-0.5 rounded text-[10px] font-bold uppercase tracking-wide">
      1st Party
    </span>
  )
}

function MentionRow({ m }) {
  const dateStr = m.published_at ? formatDate(m.published_at) : m.collected_at ? formatDate(m.collected_at) : "—"
  const firstParty = isFirstParty(m.source_url, m.entity)
  return (
    <div className="flex flex-col gap-1 px-3.5 py-2.5 border-b border-ce-border last:border-b-0">
      <div className="flex gap-2 items-center flex-wrap">
        <span className="px-2 py-0.5 rounded-full text-[11px] font-bold" style={{ background: "rgba(0,197,176,0.12)", color: ENTITY_COLORS[m.entity] || "#a0b4c8" }}>
          {m.entity}
        </span>
        <SentimentBadge sentiment={m.sentiment} />
        {firstParty && <FirstPartyBadge />}
        {m.platform && <span className="text-[11px] text-ce-subtle">{m.platform}</span>}
        <span className="text-[11px] text-ce-subtle">{dateStr}</span>
      </div>
      {m.key_phrase && <p className="m-0 text-xs italic text-ce-muted">"{m.key_phrase}"</p>}
      {m.source_url ? (
        <a href={m.source_url} target="_blank" rel="noopener noreferrer" className="text-xs text-ce-teal hover:underline break-all">
          {m.source_url}
        </a>
      ) : (
        <span className="text-xs text-ce-subtle">No URL</span>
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
    <div className="border border-ce-border rounded-xl overflow-hidden mb-3 bg-ce-card">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full text-left px-4 py-3 bg-ce-elevated border-none cursor-pointer flex items-center gap-2.5 hover:bg-ce-border/40 transition-colors"
      >
        <span className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ background: ENTITY_COLORS[entity] || "#5a7a94" }} />
        <strong className="text-sm text-white">{entity}</strong>
        <span className="text-xs text-ce-muted">
          {total} mention{total !== 1 ? "s" : ""}
          {total > 0 && ` · ${Math.round(pos/total*100)}% pos · ${Math.round(neg/total*100)}% neg`}
        </span>
        <span className="ml-auto text-xs text-ce-subtle">{open ? "▲" : "▼"}</span>
      </button>
      {open && <div>{mentions.map((m, i) => <MentionRow key={m.id || i} m={m} />)}</div>}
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

  const inputClass = "rounded-lg border border-ce-border bg-ce-elevated px-3 py-1.5 text-sm text-white focus:outline-none focus:ring-1 focus:ring-ce-teal focus:border-ce-teal"

  return (
    <div className="max-w-[900px] mx-auto p-6 animate-fade-in">
      <header className="mb-5">
        <div className="flex justify-between items-start flex-wrap gap-3">
          <div>
            <h1 className="text-2xl font-bold text-white m-0">Daily Mentions</h1>
            <p className="text-ce-muted mt-1 text-[13px]">
              All mentions across all companies, filtered by date
            </p>
            <a href="/competitive-intelligence" className="text-xs text-ce-teal hover:underline">← Back to Competitive Intelligence</a>
          </div>
          <Button variant="primary" onClick={() => setShowEmailPanel(p => !p)}>
            Email These Mentions
          </Button>
        </div>
      </header>

      {/* Email panel */}
      {showEmailPanel && (
        <div className="bg-ce-teal/5 border border-ce-teal/30 rounded-xl p-4 mb-5">
          <h3 className="m-0 mb-3 text-[15px] text-ce-teal font-semibold">Send Mentions via Email</h3>
          <div className="flex gap-2.5 items-center flex-wrap">
            <label className="text-[13px] text-ce-muted">To:</label>
            <input
              type="email" value={emailTo}
              onChange={e => setEmailTo(e.target.value)}
              className={`${inputClass} min-w-[240px]`}
            />
            <Button
              variant="primary" size="sm"
              onClick={sendEmail} disabled={sending || !mentions || mentions.length === 0}
              loading={sending}
            >
              {sending ? "Sending..." : `Send ${totalCount} mentions`}
            </Button>
          </div>
          <p className="text-xs text-ce-subtle mt-2">
            Will send {totalCount} mentions ({urlCount} with links) for {dateFrom} → {dateTo}
            {" "}· filtered by <strong className="text-ce-muted">{dateField === "published_at" ? "publish date" : "collection date"}</strong>
          </p>
          {emailResult && (
            <div className={`mt-2.5 px-3 py-2 rounded-lg text-sm font-semibold ${
              emailResult.status === "sent" ? "bg-emerald-500/20 text-emerald-400" : "bg-red-500/20 text-red-400"
            }`}>
              {emailResult.status === "sent"
                ? `Sent to ${emailResult.to} · Resend ID: ${emailResult.resend_id}`
                : `Error: ${emailResult.message}`}
            </div>
          )}
        </div>
      )}

      {/* Filters */}
      <div className="bg-ce-card border border-ce-border rounded-xl p-4 mb-5 flex flex-col gap-3">
        <div className="flex gap-2 items-center flex-wrap">
          <span className="text-xs text-ce-subtle">Filter by:</span>
          {[
            ["published_at", "Published date"],
            ["collected_at", "Collection date"],
          ].map(([val, label]) => (
            <button
              key={val}
              onClick={() => setDateField(val)}
              className={`px-3 py-1.5 rounded-lg text-xs border ${
                dateField === val ? "bg-ce-teal/20 text-ce-teal border-ce-teal/50 font-bold" : "border-ce-border text-ce-muted font-normal"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="flex gap-2 flex-wrap">
          <span className="text-xs text-ce-subtle self-center">Quick range:</span>
          {[
            ["Today",    isoToday(),      isoToday()     ],
            ["Yesterday",isoNDaysAgo(1),  isoNDaysAgo(1) ],
            ["Last 7d",  isoNDaysAgo(7),  isoToday()     ],
            ["Last 30d", isoNDaysAgo(30), isoToday()     ],
          ].map(([label, from, to]) => (
            <button
              key={label}
              onClick={() => setQuickRange(from, to)}
              className={`px-3 py-1.5 rounded-lg text-xs border ${
                (dateFrom === from && dateTo === to) ? "bg-ce-teal/20 text-ce-teal border-ce-teal/50 font-bold" : "border-ce-border text-ce-muted font-normal"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="flex gap-3 items-center flex-wrap">
          <label className="text-[13px] text-ce-muted flex items-center gap-1.5">
            From:
            <input type="date" value={dateFrom} onChange={e => setDateFrom(e.target.value)} className={inputClass} />
          </label>
          <label className="text-[13px] text-ce-muted flex items-center gap-1.5">
            To:
            <input type="date" value={dateTo} onChange={e => setDateTo(e.target.value)} className={inputClass} />
          </label>
          <select value={entityFilter} onChange={e => setEntityFilter(e.target.value)} className={inputClass}>
            <option value="">All companies</option>
            {ENTITY_NAMES.map(n => <option key={n} value={n}>{n}</option>)}
          </select>
          <select value={platformFilter} onChange={e => setPlatformFilter(e.target.value)} className={inputClass}>
            <option value="">All platforms</option>
            {platforms.map(p => <option key={p} value={p}>{p}</option>)}
          </select>
        </div>

        <div className="flex gap-2 items-center flex-wrap">
          <span className="text-xs text-ce-subtle">Sentiment:</span>
          {[
            { value: "",         label: "All" },
            { value: "positive", label: "Positive" },
            { value: "negative", label: "Negative" },
            { value: "neutral",  label: "Neutral" },
            { value: "mixed",    label: "Mixed" },
          ].map(({ value, label }) => {
            const active = sentimentFilter === value
            const c = COLORS[value] || { bg: "bg-slate-500/20", text: "text-slate-400" }
            return (
              <button
                key={value}
                onClick={() => setSentimentFilter(value)}
                className={`px-3 py-1.5 rounded-lg text-xs border ${
                  active ? `${c.bg} ${c.text} border-current font-bold` : "border-ce-border text-ce-muted font-normal"
                }`}
              >
                {label}
              </button>
            )
          })}
        </div>
      </div>

      {/* Summary bar */}
      {mentions !== null && !loading && (
        <div className="flex gap-4 mb-4 flex-wrap text-[13px] text-ce-muted">
          <span><strong className="text-white">{totalCount}</strong> mentions</span>
          <span><strong className="text-white">{urlCount}</strong> with links</span>
          <span><strong className="text-white">{Object.keys(byEntity).length}</strong> companies</span>
        </div>
      )}

      {/* Content Sentiment Brief */}
      {!loading && mentions !== null && briefTotal > 0 && (
        <div className="bg-ce-card border border-ce-border rounded-xl p-5 mb-5">
          <div className="flex justify-between items-start flex-wrap gap-2 mb-3.5">
            <div>
              <span className="text-[11px] font-bold text-ce-subtle uppercase tracking-wider">
                Content Sentiment Brief
              </span>
              <p className="mt-0.5 text-xs text-ce-subtle">{briefLabel()}</p>
            </div>
            <span className={`px-3 py-1 rounded-full text-xs font-bold capitalize ${COLORS[dominantSentiment]?.bg || "bg-slate-500/20"} ${COLORS[dominantSentiment]?.text || "text-slate-400"}`}>
              {dominantSentiment}
            </span>
          </div>

          {/* Stacked bar */}
          <div className="flex h-2.5 rounded-md overflow-hidden mb-3">
            {posPct > 0 && <div style={{ width: `${posPct}%`, background: COLORS.positive.bar }} title={`Positive ${posPct}%`} />}
            {negPct > 0 && <div style={{ width: `${negPct}%`, background: COLORS.negative.bar }} title={`Negative ${negPct}%`} />}
            {mixPct > 0 && <div style={{ width: `${mixPct}%`, background: COLORS.mixed.bar }} title={`Mixed ${mixPct}%`} />}
            {neuPct > 0 && <div style={{ width: `${neuPct}%`, background: COLORS.neutral.bar }} title={`Neutral ${neuPct}%`} />}
          </div>

          {/* Breakdown numbers */}
          <div className="flex gap-5 flex-wrap mb-2.5">
            {[
              { label: "Positive", count: briefPos, pct: posPct, className: "text-emerald-400" },
              { label: "Negative", count: briefNeg, pct: negPct, className: "text-red-400" },
              { label: "Mixed",    count: briefMix, pct: mixPct, className: "text-amber-400" },
              { label: "Neutral",  count: briefNeu, pct: neuPct, className: "text-slate-400" },
            ].map(({ label, count, pct, className }) => count > 0 && (
              <div key={label} className="flex flex-col gap-0.5">
                <span className={`text-lg font-bold ${className}`}>{pct}%</span>
                <span className="text-[11px] text-ce-subtle">{label} · {count}</span>
              </div>
            ))}
          </div>

          <p className="m-0 text-sm text-ce-muted italic">{briefNarrative()}</p>
        </div>
      )}

      {loading && <p className="text-ce-subtle">Loading...</p>}

      {!loading && mentions !== null && mentions.length === 0 && (
        <EmptyState icon={Inbox} title="No mentions found" description="No mentions found for the selected date range." />
      )}

      {!loading && [...entityKeys, ...otherKeys].map(entity => (
        <EntityGroup key={entity} entity={entity} mentions={byEntity[entity] || []} />
      ))}
    </div>
  )
}
