"use client";

import { useEffect, useState } from "react";
import {
  getCompetitors,
  getAllDevelopments,
  addCompetitor,
  removeCompetitor,
  addCompetitorDevelopment,
  getLatestDigest,
  getDigestHistory,
  runJob,
} from "@/lib/api";
import { formatMentionedAmount, formatPriceRange } from "@/lib/competitorFormat";

const TYPE_COLORS = {
  funding: "bg-green-100 text-green-800",
  partnership: "bg-blue-100 text-blue-800",
  leadership_change: "bg-purple-100 text-purple-800",
  pricing_change: "bg-orange-100 text-orange-800",
  feature_launch: "bg-sky-100 text-sky-800",
  other: "bg-gray-100 text-gray-700",
};

const TYPE_LABELS = {
  funding: "💰 Funding",
  partnership: "🤝 Partnership",
  leadership_change: "👤 Leadership",
  pricing_change: "💲 Pricing",
  feature_launch: "🚀 Feature Launch",
  other: "📌 Other",
};

const PLATFORM_ICONS = {
  linkedin: "💼",
  google_news: "📰",
  reddit: "🟠",
  newsapi: "📡",
  twitter: "🐦",
  youtube: "📺",
};

function relevanceTier(score) {
  if (score >= 70) return { label: "🔴 High", className: "bg-red-100 text-red-800" };
  if (score >= 40) return { label: "🟡 Medium", className: "bg-amber-100 text-amber-800" };
  return { label: "⚪ Low", className: "bg-gray-100 text-gray-700" };
}

function formatDate(value) {
  if (!value) return "";
  const d = new Date(value);
  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  return `${String(d.getDate()).padStart(2, "0")} ${months[d.getMonth()]} ${d.getFullYear()}`;
}

function formatDateTime(value) {
  if (!value) return "";
  const d = new Date(value);
  return `${formatDate(value)}, ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

function TypeBadge({ type }) {
  return (
    <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${TYPE_COLORS[type] || TYPE_COLORS.other}`}>
      {TYPE_LABELS[type] || type}
    </span>
  );
}

function RelevanceBadge({ score }) {
  const tier = relevanceTier(score);
  return (
    <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${tier.className}`}>
      {tier.label} ({score})
    </span>
  );
}

function MentionedAmountBadge({ development }) {
  const formatted = formatMentionedAmount(
    development.mentioned_amount,
    development.mentioned_amount_unit,
    development.mentioned_currency
  );
  if (!formatted) return null;
  return (
    <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800">
      {formatted}
      {development.funding_round ? ` · ${development.funding_round}` : ""}
      {development.pricing_period ? `/${development.pricing_period}` : ""}
    </span>
  );
}

function DevelopmentCard({ development }) {
  return (
    <div className="bg-white rounded-lg border border-gray-200 p-4 space-y-2">
      <div className="flex items-start justify-between">
        <div className="space-y-1">
          <p className="font-semibold text-gray-900">{development.competitor_name}</p>
          <div className="flex items-center gap-2">
            <TypeBadge type={development.development_type} />
            <MentionedAmountBadge development={development} />
          </div>
        </div>
        <RelevanceBadge score={development.relevance_score} />
      </div>
      <p className="text-sm text-gray-700">{development.summary}</p>
      <div className="flex items-center justify-between text-xs text-gray-500">
        <span>{formatDate(development.detected_date)}</span>
        {development.source_url && (
          <a
            href={development.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-blue-600 hover:underline"
          >
            View source →
          </a>
        )}
      </div>
    </div>
  );
}

function FeedTab() {
  const [developments, setDevelopments] = useState(null);
  const [competitors, setCompetitors] = useState([]);
  const [loadError, setLoadError] = useState("");
  const [competitorFilter, setCompetitorFilter] = useState("all");
  const [typeFilter, setTypeFilter] = useState("all");

  useEffect(() => {
    Promise.all([getAllDevelopments(), getCompetitors()])
      .then(([devs, comps]) => {
        setDevelopments(devs);
        setCompetitors(comps);
      })
      .catch(() => setLoadError("Failed to load competitor developments"));
  }, []);

  if (loadError) return <p className="text-sm text-red-600">{loadError}</p>;
  if (developments === null) return <p className="text-sm text-gray-500">Loading developments...</p>;

  const filtered = developments.filter((d) => {
    if (competitorFilter !== "all" && d.competitor_id !== competitorFilter) return false;
    if (typeFilter !== "all" && d.development_type !== typeFilter) return false;
    return true;
  });

  const high = filtered.filter((d) => d.relevance_score >= 70).length;
  const medium = filtered.filter((d) => d.relevance_score >= 40 && d.relevance_score < 70).length;
  const low = filtered.filter((d) => d.relevance_score < 40).length;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-3">
        <select
          value={competitorFilter}
          onChange={(e) => setCompetitorFilter(e.target.value)}
          className="rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          <option value="all">All Competitors</option>
          {competitors.map((c) => (
            <option key={c.id} value={c.id}>
              {c.competitor_name}
            </option>
          ))}
        </select>

        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          <option value="all">All Types</option>
          {Object.keys(TYPE_LABELS).map((t) => (
            <option key={t} value={t}>
              {TYPE_LABELS[t]}
            </option>
          ))}
        </select>
      </div>

      <p className="text-sm text-gray-600">
        Showing {filtered.length} development{filtered.length === 1 ? "" : "s"} across{" "}
        {new Set(filtered.map((d) => d.competitor_id)).size} competitor
        {new Set(filtered.map((d) => d.competitor_id)).size === 1 ? "" : "s"} &nbsp;|&nbsp; 🔴 High: {high}{" "}
        &nbsp;🟡 Medium: {medium} &nbsp;⚪ Low: {low}
      </p>

      <div className="space-y-3">
        {filtered.length === 0 ? (
          <p className="text-sm text-gray-500">No developments match the current filters.</p>
        ) : (
          filtered.map((d) => <DevelopmentCard key={d.id} development={d} />)
        )}
      </div>
    </div>
  );
}

function ScoreDistributionBar({ distribution }) {
  const high = distribution["high (>=70)"] || 0;
  const medium = distribution["medium (40-69)"] || 0;
  const low = distribution["low (<40)"] || 0;
  const total = high + medium + low || 1;

  return (
    <div className="space-y-1">
      <div className="flex h-4 w-full overflow-hidden rounded-full bg-gray-100">
        <div className="bg-red-400" style={{ width: `${(high / total) * 100}%` }} />
        <div className="bg-amber-400" style={{ width: `${(medium / total) * 100}%` }} />
        <div className="bg-gray-300" style={{ width: `${(low / total) * 100}%` }} />
      </div>
      <p className="text-xs text-gray-600">
        🔴 High ({high}) &nbsp;|&nbsp; 🟡 Medium ({medium}) &nbsp;|&nbsp; ⚪ Low ({low})
      </p>
    </div>
  );
}

function DigestHistoryEntry({ record }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="border border-gray-200 rounded-md p-3">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-gray-800">{formatDateTime(record.created_at)}</p>
          <p className="text-xs text-gray-500">{record.total_developments} developments analysed</p>
        </div>
        <button
          type="button"
          onClick={() => setExpanded((v) => !v)}
          className="rounded-md bg-gray-100 px-3 py-1 text-xs font-medium text-gray-700 hover:bg-gray-200 transition-colors"
        >
          {expanded ? "Hide" : "View"}
        </button>
      </div>
      {expanded && (
        <div className="mt-3 space-y-2 border-t border-gray-100 pt-3">
          {record.content.top_developments.map((d, i) => (
            <div key={i} className="text-sm">
              <span className="font-medium text-gray-800">{d.competitor_name}</span>{" "}
              <span className="text-gray-500">({d.relevance_score})</span> — {d.ai_summary || d.summary}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function DigestTab() {
  const [digest, setDigest] = useState(undefined); // undefined = not fetched, null = none, object = loaded
  const [loadError, setLoadError] = useState("");
  const [generating, setGenerating] = useState(false);
  const [history, setHistory] = useState(null);
  const [showHistory, setShowHistory] = useState(false);

  useEffect(() => {
    load();
  }, []);

  function load() {
    getLatestDigest()
      .then((data) => setDigest(data.digest === null ? null : data))
      .catch(() => setLoadError("Failed to load digest"));
  }

  async function handleGenerate() {
    setGenerating(true);
    setLoadError("");
    try {
      await runJob("weekly_intelligence_digest");
      load();
    } catch (err) {
      setLoadError("Failed to generate digest");
    } finally {
      setGenerating(false);
    }
  }

  function handleShowHistory() {
    setShowHistory(true);
    if (!history) {
      getDigestHistory()
        .then(setHistory)
        .catch(() => setLoadError("Failed to load digest history"));
    }
  }

  if (loadError) return <p className="text-sm text-red-600">{loadError}</p>;
  if (digest === undefined) return <p className="text-sm text-gray-500">Loading digest...</p>;

  if (digest === null) {
    return (
      <div className="space-y-3">
        <p className="text-sm text-gray-500">No digest has been generated yet.</p>
        <button
          type="button"
          onClick={handleGenerate}
          disabled={generating}
          className="rounded-md bg-blue-600 text-white px-4 py-2 text-sm font-medium hover:bg-blue-700 disabled:opacity-50 transition-colors"
        >
          {generating ? "Generating..." : "Generate Digest Now"}
        </button>
      </div>
    );
  }

  const { content } = digest;

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-lg border border-gray-200 p-4 space-y-2">
        <p className="text-lg font-semibold text-gray-900">📊 Competitor Intelligence Digest</p>
        <p className="text-sm text-gray-600">
          Week: {digest.week_start} → {digest.week_end}
        </p>
        <p className="text-sm text-gray-600">Generated: {formatDateTime(content.generated_at)}</p>
        <p className="text-sm text-gray-600">
          {digest.total_developments} developments analysed across{" "}
          {Object.keys(content.by_competitor).length} competitors
        </p>
        <ScoreDistributionBar distribution={content.score_distribution} />
      </div>

      <div className="space-y-3">
        {content.top_developments.map((d, i) => (
          <div key={i} className="bg-white rounded-lg border border-gray-200 p-4 space-y-2">
            <div className="flex items-start justify-between">
              <div className="space-y-1">
                <p className="font-semibold text-gray-900">{d.competitor_name}</p>
                <div className="flex items-center gap-2">
                  <TypeBadge type={d.development_type} />
                  <MentionedAmountBadge development={d} />
                </div>
              </div>
              <RelevanceBadge score={d.relevance_score} />
            </div>
            <p className="text-base text-gray-900">{d.ai_summary}</p>
            <p className="text-xs text-gray-500">
              <span className="font-medium">Source details:</span> {d.summary}
            </p>
            <p className="text-xs text-gray-400">{formatDate(d.detected_date)}</p>
          </div>
        ))}
      </div>

      <div>
        {!showHistory ? (
          <button
            type="button"
            onClick={handleShowHistory}
            className="rounded-md bg-gray-100 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-200 transition-colors"
          >
            View Full History
          </button>
        ) : (
          <div className="space-y-2">
            <p className="text-sm font-semibold text-gray-900">Digest History</p>
            {history === null ? (
              <p className="text-sm text-gray-500">Loading history...</p>
            ) : (
              history.map((record) => <DigestHistoryEntry key={record.id} record={record} />)
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function AddDevelopmentForm({ competitorId, onAdded, onCancel }) {
  const [developmentType, setDevelopmentType] = useState("feature_launch");
  const [summary, setSummary] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [mentionedAmount, setMentionedAmount] = useState("");
  const [mentionedAmountUnit, setMentionedAmountUnit] = useState("crore");
  const [fundingRound, setFundingRound] = useState("");
  const [pricingPeriod, setPricingPeriod] = useState("month");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const showAmountFields = developmentType === "funding" || developmentType === "pricing_change";

  async function handleSubmit() {
    if (!summary.trim()) return;
    setSaving(true);
    setError("");
    try {
      await addCompetitorDevelopment(competitorId, {
        development_type: developmentType,
        summary: summary.trim(),
        source_url: sourceUrl.trim() || undefined,
        mentioned_amount: mentionedAmount.trim() ? Number(mentionedAmount) : undefined,
        mentioned_amount_unit: mentionedAmount.trim() && developmentType === "funding" ? mentionedAmountUnit : undefined,
        funding_round: developmentType === "funding" ? fundingRound.trim() || undefined : undefined,
        pricing_period: developmentType === "pricing_change" && mentionedAmount.trim() ? pricingPeriod : undefined,
      });
      onAdded();
    } catch (err) {
      setError("Failed to add development");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="border-t border-gray-100 pt-3 mt-3 space-y-2">
      <select
        value={developmentType}
        onChange={(e) => setDevelopmentType(e.target.value)}
        className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        {Object.keys(TYPE_LABELS).map((t) => (
          <option key={t} value={t}>
            {TYPE_LABELS[t]}
          </option>
        ))}
      </select>
      <textarea
        placeholder="Summary"
        value={summary}
        onChange={(e) => setSummary(e.target.value)}
        rows={2}
        className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
      />
      {showAmountFields && (
        <div className="space-y-2 bg-gray-50 rounded-md p-2">
          <p className="text-xs text-gray-500">
            Enter the actual figure here — it drives the relevance score, the prose above does not.
          </p>
          <div className="flex gap-2">
            <input
              type="number"
              placeholder={developmentType === "funding" ? "Amount" : "Amount (₹)"}
              value={mentionedAmount}
              onChange={(e) => setMentionedAmount(e.target.value)}
              className="flex-1 rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            {developmentType === "funding" ? (
              <select
                value={mentionedAmountUnit}
                onChange={(e) => setMentionedAmountUnit(e.target.value)}
                className="rounded-md border border-gray-300 px-2 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="crore">Crore</option>
                <option value="lakh">Lakh</option>
              </select>
            ) : (
              <select
                value={pricingPeriod}
                onChange={(e) => setPricingPeriod(e.target.value)}
                className="rounded-md border border-gray-300 px-2 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="month">/month</option>
                <option value="year">/year</option>
              </select>
            )}
          </div>
          {developmentType === "funding" && (
            <input
              type="text"
              placeholder="Funding round (e.g. Series A)"
              value={fundingRound}
              onChange={(e) => setFundingRound(e.target.value)}
              className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          )}
        </div>
      )}
      <input
        type="text"
        placeholder="Source URL (optional)"
        value={sourceUrl}
        onChange={(e) => setSourceUrl(e.target.value)}
        className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
      />
      <div className="flex gap-2">
        <button
          type="button"
          onClick={handleSubmit}
          disabled={saving}
          className="rounded-md bg-blue-600 text-white px-3 py-1.5 text-sm font-medium hover:bg-blue-700 disabled:opacity-50 transition-colors"
        >
          {saving ? "Adding..." : "Submit"}
        </button>
        <button
          type="button"
          onClick={onCancel}
          className="rounded-md bg-gray-100 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-200 transition-colors"
        >
          Cancel
        </button>
      </div>
      {error && <p className="text-xs text-red-600">{error}</p>}
    </div>
  );
}

function CompetitorCard({ competitor, onRemoved }) {
  const [addingDev, setAddingDev] = useState(false);
  const [devAdded, setDevAdded] = useState(false);

  async function handleRemove() {
    if (!window.confirm(`Remove ${competitor.competitor_name} and all its tracked developments?`)) return;
    await removeCompetitor(competitor.id);
    onRemoved(competitor.id);
  }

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
          <span
            key={i}
            className="inline-flex items-center gap-1 text-xs text-gray-600 bg-gray-50 rounded px-2 py-1"
          >
            <span>{PLATFORM_ICONS[ch.platform] || "🔗"}</span>
            <span className="truncate max-w-[200px]">{ch.url || ch.query}</span>
          </span>
        ))}
      </div>

      <div className="flex items-center justify-between pt-1">
        {devAdded ? (
          <span className="text-xs text-green-700">Development added ✓</span>
        ) : (
          <button
            type="button"
            onClick={() => setAddingDev((v) => !v)}
            className="rounded-md bg-gray-100 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-200 transition-colors"
          >
            {addingDev ? "Close" : "Add Development"}
          </button>
        )}
        <button
          type="button"
          onClick={handleRemove}
          className="rounded-md bg-red-50 px-3 py-1.5 text-sm font-medium text-red-600 hover:bg-red-100 transition-colors"
        >
          Remove
        </button>
      </div>

      {addingDev && (
        <AddDevelopmentForm
          competitorId={competitor.id}
          onCancel={() => setAddingDev(false)}
          onAdded={() => {
            setAddingDev(false);
            setDevAdded(true);
          }}
        />
      )}
    </div>
  );
}

function AddCompetitorForm({ onAdded }) {
  const [name, setName] = useState("");
  const [category, setCategory] = useState("");
  const [pricingNotes, setPricingNotes] = useState("");
  const [priceMin, setPriceMin] = useState("");
  const [priceMax, setPriceMax] = useState("");
  const [pricingModel, setPricingModel] = useState("");
  const [pricingPeriod, setPricingPeriod] = useState("month");
  const [channelRows, setChannelRows] = useState([{ platform: "linkedin", url: "" }]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  function updateRow(index, field, value) {
    setChannelRows((rows) => rows.map((r, i) => (i === index ? { ...r, [field]: value } : r)));
  }

  function addRow() {
    setChannelRows((rows) => [...rows, { platform: "linkedin", url: "" }]);
  }

  function removeRow(index) {
    setChannelRows((rows) => rows.filter((_, i) => i !== index));
  }

  async function handleSubmit() {
    if (!name.trim() || !category.trim()) return;
    setSaving(true);
    setError("");

    const tracked_channels = channelRows
      .filter((r) => r.url.trim())
      .map((r) => ({ platform: r.platform, url: r.url.trim() }));

    try {
      await addCompetitor({
        competitor_name: name.trim(),
        category: category.trim(),
        tracked_channels,
        pricing_notes: pricingNotes.trim() || undefined,
        price_min: priceMin.trim() ? Number(priceMin) : undefined,
        price_max: priceMax.trim() ? Number(priceMax) : undefined,
        pricing_model: pricingModel.trim() || undefined,
        pricing_period: (priceMin.trim() || priceMax.trim()) ? pricingPeriod : undefined,
      });
      setName("");
      setCategory("");
      setPricingNotes("");
      setPriceMin("");
      setPriceMax("");
      setPricingModel("");
      setChannelRows([{ platform: "linkedin", url: "" }]);
      onAdded();
    } catch (err) {
      setError("Failed to add competitor");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="bg-white rounded-lg border border-gray-200 p-4 space-y-3">
      <h2 className="text-sm font-semibold text-gray-900">Add Competitor</h2>
      <input
        type="text"
        placeholder="Name"
        value={name}
        onChange={(e) => setName(e.target.value)}
        className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
      />
      <input
        type="text"
        placeholder="Category"
        value={category}
        onChange={(e) => setCategory(e.target.value)}
        className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
      />
      <div className="space-y-2 bg-gray-50 rounded-md p-2">
        <p className="text-xs text-gray-500">
          Structured price (used by the UI) — separate from the free-text notes below.
        </p>
        <div className="flex gap-2">
          <input
            type="number"
            placeholder="Price min (₹)"
            value={priceMin}
            onChange={(e) => setPriceMin(e.target.value)}
            className="flex-1 rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <input
            type="number"
            placeholder="Price max (₹)"
            value={priceMax}
            onChange={(e) => setPriceMax(e.target.value)}
            className="flex-1 rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <select
            value={pricingPeriod}
            onChange={(e) => setPricingPeriod(e.target.value)}
            className="rounded-md border border-gray-300 px-2 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="month">/month</option>
            <option value="year">/year</option>
          </select>
        </div>
        <input
          type="text"
          placeholder="Pricing model (e.g. subscription, freemium, enterprise)"
          value={pricingModel}
          onChange={(e) => setPricingModel(e.target.value)}
          className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>
      <input
        type="text"
        placeholder="Pricing notes (free text, optional)"
        value={pricingNotes}
        onChange={(e) => setPricingNotes(e.target.value)}
        className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
      />

      <div className="space-y-2">
        <p className="text-xs font-medium text-gray-700">Tracked channels</p>
        {channelRows.map((row, i) => (
          <div key={i} className="flex gap-2">
            <select
              value={row.platform}
              onChange={(e) => updateRow(i, "platform", e.target.value)}
              className="rounded-md border border-gray-300 px-2 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              {Object.keys(PLATFORM_ICONS).map((p) => (
                <option key={p} value={p}>
                  {PLATFORM_ICONS[p]} {p}
                </option>
              ))}
            </select>
            <input
              type="text"
              placeholder="URL"
              value={row.url}
              onChange={(e) => updateRow(i, "url", e.target.value)}
              className="flex-1 rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            {channelRows.length > 1 && (
              <button
                type="button"
                onClick={() => removeRow(i)}
                className="text-gray-500 hover:text-red-600 px-2"
              >
                ×
              </button>
            )}
          </div>
        ))}
        <button
          type="button"
          onClick={addRow}
          className="text-xs text-blue-600 hover:underline"
        >
          + Add channel
        </button>
      </div>

      <button
        type="button"
        onClick={handleSubmit}
        disabled={saving}
        className="rounded-md bg-blue-600 text-white px-4 py-2 text-sm font-medium hover:bg-blue-700 disabled:opacity-50 transition-colors"
      >
        {saving ? "Adding..." : "Add Competitor"}
      </button>
      {error && <p className="text-xs text-red-600">{error}</p>}
    </div>
  );
}

function WatchlistTab() {
  const [competitors, setCompetitors] = useState(null);
  const [loadError, setLoadError] = useState("");

  useEffect(() => {
    load();
  }, []);

  function load() {
    getCompetitors()
      .then(setCompetitors)
      .catch(() => setLoadError("Failed to load competitors"));
  }

  function handleRemoved(id) {
    setCompetitors((prev) => prev.filter((c) => c.id !== id));
  }

  if (loadError) return <p className="text-sm text-red-600">{loadError}</p>;
  if (competitors === null) return <p className="text-sm text-gray-500">Loading watchlist...</p>;

  return (
    <div className="space-y-4">
      <p className="text-xs text-gray-500">
        Full add/remove management also available in{" "}
        <a href="/settings" className="text-blue-600 hover:underline">
          Settings → Competitor Watchlist
        </a>
        .
      </p>

      <div className="space-y-3">
        {competitors.map((c) => (
          <CompetitorCard key={c.id} competitor={c} onRemoved={handleRemoved} />
        ))}
      </div>

      <AddCompetitorForm onAdded={load} />
    </div>
  );
}

export default function CompetitorsPage() {
  const [activeTab, setActiveTab] = useState("feed");

  const tabs = [
    { key: "feed", label: "Recent Developments" },
    { key: "digest", label: "Weekly Digest" },
    { key: "watchlist", label: "Watchlist" },
  ];

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-gray-900">Competitor Watch</h1>
        <p className="text-sm text-gray-500">
          Tracked competitor developments, intelligence digests, and watchlist management.
        </p>
      </div>

      <div className="flex gap-2 border-b border-gray-200">
        {tabs.map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => setActiveTab(tab.key)}
            className={`px-3 py-2 text-sm font-medium border-b-2 transition-colors ${
              activeTab === tab.key
                ? "border-blue-600 text-blue-600"
                : "border-transparent text-gray-500 hover:text-gray-700"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {activeTab === "feed" && <FeedTab />}
      {activeTab === "digest" && <DigestTab />}
      {activeTab === "watchlist" && <WatchlistTab />}
    </div>
  );
}
