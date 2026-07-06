"use client";

import { useEffect, useState } from "react";
import { getSettings, patchSettings, getCompetitors, addCompetitor, removeCompetitor } from "@/lib/api";
import { formatPriceRange } from "@/lib/competitorFormat";
import Button from "@/components/ui/Button";
import Card from "@/components/ui/Card";

function ToggleRow({ label, checked, onChange, badge }) {
  return (
    <div className="flex items-center justify-between py-2">
      <div className="flex items-center gap-2">
        <span className="text-sm font-medium text-white">{label}</span>
        {badge && (
          <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-400 border border-amber-500/30">
            {badge}
          </span>
        )}
      </div>
      <button
        type="button"
        onClick={() => onChange(!checked)}
        className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
          checked ? "bg-ce-teal" : "bg-ce-border"
        }`}
      >
        <span
          className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
            checked ? "translate-x-6" : "translate-x-1"
          }`}
        />
      </button>
    </div>
  );
}

const PLATFORM_ICONS = {
  linkedin: "💼",
  google_news: "📰",
  reddit: "🟠",
  newsapi: "📡",
  twitter: "🐦",
  youtube: "📺",
};

const inputClass = "w-full rounded-lg border border-ce-border bg-ce-elevated px-3 py-2 text-sm text-white placeholder-ce-subtle focus:outline-none focus:ring-1 focus:ring-ce-teal focus:border-ce-teal";

function CompetitorWatchlistSection() {
  const [competitors, setCompetitors] = useState(null);
  const [loadError, setLoadError] = useState("");
  const [name, setName] = useState("");
  const [category, setCategory] = useState("");
  const [channels, setChannels] = useState("");
  const [priceMin, setPriceMin] = useState("");
  const [priceMax, setPriceMax] = useState("");
  const [pricingModel, setPricingModel] = useState("");
  const [adding, setAdding] = useState(false);
  const [addError, setAddError] = useState("");

  useEffect(() => {
    load();
  }, []);

  function load() {
    getCompetitors()
      .then(setCompetitors)
      .catch(() => setLoadError("Failed to load competitors"));
  }

  async function handleAdd() {
    if (!name.trim() || !category.trim()) return;
    setAdding(true);
    setAddError("");

    const tracked_channels = channels
      .split(",")
      .map((url) => url.trim())
      .filter(Boolean)
      .map((url) => ({ platform: "url", url }));

    try {
      await addCompetitor({
        competitor_name: name.trim(),
        category: category.trim(),
        tracked_channels,
        price_min: priceMin.trim() ? Number(priceMin) : undefined,
        price_max: priceMax.trim() ? Number(priceMax) : undefined,
        pricing_model: pricingModel.trim() || undefined,
      });
      setName("");
      setCategory("");
      setChannels("");
      setPriceMin("");
      setPriceMax("");
      setPricingModel("");
      load();
    } catch (err) {
      setAddError("Failed to add competitor");
    } finally {
      setAdding(false);
    }
  }

  async function handleRemove(competitor) {
    if (!window.confirm(`Remove ${competitor.competitor_name} and all its tracked developments?`)) {
      return;
    }
    try {
      await removeCompetitor(competitor.id);
      setCompetitors((prev) => prev.filter((c) => c.id !== competitor.id));
    } catch (err) {
      setLoadError("Failed to remove competitor");
    }
  }

  return (
    <Card className="p-5">
      <h2 className="text-sm font-semibold text-white mb-3">Competitor Watchlist</h2>

      {loadError && <p className="text-sm text-red-400 mb-2">{loadError}</p>}

      {competitors === null ? (
        <p className="text-sm text-ce-subtle">Loading competitors...</p>
      ) : competitors.length === 0 ? (
        <p className="text-sm text-ce-subtle mb-3">No competitors tracked yet</p>
      ) : (
        <div className="divide-y divide-ce-border mb-4">
          {competitors.map((c) => (
            <div key={c.id} className="flex items-center justify-between py-2.5">
              <div>
                <p className="text-sm font-medium text-white">{c.competitor_name}</p>
                <p className="text-xs text-ce-subtle mb-1">
                  {c.category} · {(c.tracked_channels || []).length} channel
                  {(c.tracked_channels || []).length === 1 ? "" : "s"}
                  {formatPriceRange(c.price_min, c.price_max, c.pricing_period) &&
                    ` · 💲 ${formatPriceRange(c.price_min, c.price_max, c.pricing_period)}`}
                </p>
                <div className="flex flex-wrap gap-2">
                  {(c.tracked_channels || []).map((ch, i) => (
                    <span
                      key={i}
                      className="inline-flex items-center gap-1 text-xs text-ce-muted bg-ce-elevated rounded px-1.5 py-0.5"
                    >
                      <span>{PLATFORM_ICONS[ch.platform] || "🔗"}</span>
                      <span className="truncate max-w-[180px]">{ch.url || ch.query}</span>
                    </span>
                  ))}
                </div>
              </div>
              <Button variant="danger" size="sm" onClick={() => handleRemove(c)}>
                Remove
              </Button>
            </div>
          ))}
        </div>
      )}

      <div className="border-t border-ce-border pt-3 space-y-2">
        <p className="text-xs font-medium text-ce-muted">Add Competitor</p>
        <input type="text" placeholder="Name" value={name} onChange={(e) => setName(e.target.value)} className={inputClass} />
        <input type="text" placeholder="Category" value={category} onChange={(e) => setCategory(e.target.value)} className={inputClass} />
        <input
          type="text"
          placeholder="Tracked channels (comma-separated URLs)"
          value={channels}
          onChange={(e) => setChannels(e.target.value)}
          className={inputClass}
        />
        <div className="flex gap-2">
          <input
            type="number"
            placeholder="Price min (₹)"
            value={priceMin}
            onChange={(e) => setPriceMin(e.target.value)}
            className={`flex-1 ${inputClass}`}
          />
          <input
            type="number"
            placeholder="Price max (₹)"
            value={priceMax}
            onChange={(e) => setPriceMax(e.target.value)}
            className={`flex-1 ${inputClass}`}
          />
        </div>
        <input
          type="text"
          placeholder="Pricing model (e.g. subscription, freemium)"
          value={pricingModel}
          onChange={(e) => setPricingModel(e.target.value)}
          className={inputClass}
        />
        <Button variant="primary" size="sm" onClick={handleAdd} disabled={adding} loading={adding}>
          {adding ? "Adding..." : "Add"}
        </Button>
        {addError && <p className="text-xs text-red-400">{addError}</p>}
      </div>
    </Card>
  );
}

function intArrayToText(arr) {
  return (arr || []).join(", ");
}

function textToIntArray(text) {
  return text
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean)
    .map((s) => parseInt(s, 10))
    .filter((n) => !Number.isNaN(n));
}

export default function SettingsPage() {
  const [form, setForm] = useState(null);
  const [dormancyText, setDormancyText] = useState("");
  const [transactionDormancyText, setTransactionDormancyText] = useState("");
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    getSettings().then((data) => {
      setForm(data);
      setDormancyText(intArrayToText(data.dormancy_threshold_days));
      setTransactionDormancyText(intArrayToText(data.transaction_dormancy_threshold_days));
    });
  }, []);

  function update(field, value) {
    setForm((prev) => ({ ...prev, [field]: value }));
  }

  async function handleSave() {
    setSaving(true);
    setError("");

    try {
      const updated = await patchSettings(undefined, {
        dormancy_threshold_days: textToIntArray(dormancyText),
        payment_risk_enabled: form.payment_risk_enabled,
        transaction_dormancy_threshold_days: textToIntArray(transactionDormancyText),
        feature_adoption_gap_days: form.feature_adoption_gap_days,
      });
      setForm(updated);
      setMessage("Settings saved");
      setTimeout(() => setMessage(""), 2000);
    } catch (err) {
      setError("Failed to save settings");
    } finally {
      setSaving(false);
    }
  }

  if (!form) {
    return (
      <div className="p-6">
        <p className="text-sm text-ce-subtle">Loading settings...</p>
      </div>
    );
  }

  return (
    <div className="p-6 animate-fade-in">
      <div className="max-w-2xl space-y-6">
        <h1 className="text-2xl font-bold text-white">Settings</h1>

        {/* Section 1 — approval policy banner (read-only, locked in V2) */}
        <div className="bg-ce-teal/10 border border-ce-teal/30 text-ce-teal text-sm rounded-lg p-3">
          {form.approval_note}
        </div>

        {/* Section 2 — login dormancy thresholds */}
        <Card className="p-5">
          <h2 className="text-sm font-semibold text-white mb-2">Login dormancy thresholds</h2>
          <p className="text-xs text-ce-subtle mb-3">
            Days since last login that trigger a dormancy alert (comma-separated).
          </p>
          <input type="text" value={dormancyText} onChange={(e) => setDormancyText(e.target.value)} className={inputClass} />
        </Card>

        {/* Section 3 — transaction dormancy thresholds */}
        <Card className="p-5">
          <h2 className="text-sm font-semibold text-white mb-2">Transaction dormancy thresholds</h2>
          <p className="text-xs text-ce-subtle mb-3">
            Days since last transaction that trigger a dormancy alert (comma-separated).
          </p>
          <input
            type="text"
            value={transactionDormancyText}
            onChange={(e) => setTransactionDormancyText(e.target.value)}
            className={inputClass}
          />
        </Card>

        {/* Section 4 — feature adoption gap */}
        <Card className="p-5">
          <h2 className="text-sm font-semibold text-white mb-2">Feature adoption gap</h2>
          <p className="text-xs text-ce-subtle mb-3">
            Days since onboarding before flagging an unused feature.
          </p>
          <input
            type="number"
            min={0}
            value={form.feature_adoption_gap_days}
            onChange={(e) => update("feature_adoption_gap_days", Number(e.target.value))}
            className={inputClass}
          />
        </Card>

        {/* Section 5 — payment risk detection */}
        <Card className="p-5">
          <h2 className="text-sm font-semibold text-white mb-2">Payment risk detection</h2>
          <ToggleRow
            label="Flag failed payments as PAYMENT_RISK alerts"
            checked={form.payment_risk_enabled}
            onChange={(v) => update("payment_risk_enabled", v)}
          />
        </Card>

        {/* Section 6 — auto-approve (locked, read-only in V2) */}
        <Card className="p-5">
          <h2 className="text-sm font-semibold text-white mb-2">Auto-approve</h2>
          <ToggleRow label="Auto-approve enabled" checked={form.auto_approve_locked} onChange={() => {}} />
          <p className="text-xs text-ce-subtle mt-1">
            Locked — no auto-approve exceptions exist in V2. Every MFD-facing message requires RM approval.
          </p>
        </Card>

        {/* Section 7 — Competitor Watchlist */}
        <CompetitorWatchlistSection />

        {/* Save */}
        <div className="flex items-center gap-3">
          <Button variant="primary" onClick={handleSave} disabled={saving} loading={saving}>
            {saving ? "Saving..." : "Save"}
          </Button>
          {message && <span className="text-sm text-emerald-400">{message}</span>}
          {error && <span className="text-sm text-red-400">{error}</span>}
        </div>
      </div>
    </div>
  );
}
