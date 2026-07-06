"use client";

import { useEffect, useState } from "react";
import {
  getAlerts,
  approveAlert,
  rejectAlert,
  editAlert,
  getFollowStatus,
} from "@/lib/api";
import { ALERT_TYPE_LABELS } from "@/lib/alertLabels";
import { formatTriggerMetrics } from "@/lib/triggerMetrics";
import IntelligenceDigestWidget from "@/components/IntelligenceDigestWidget";
import Button from "@/components/ui/Button";

const PREVIEW_LENGTH = 180;
const BRAND_ALERT_LIMIT = 20;
const LIFECYCLE_ALERT_LIMIT = 20;

const BRAND_TYPES = ["follow_prompt", "similar_content"];

// Picks at most one alert per distinct type first (so every kind is
// represented in a cluttered queue), then fills remaining slots up to the
// limit with the next items in the given (already-sorted) order.
function selectDiverse(sortedAlerts, limit) {
  const oneEach = [];
  const seenTypes = new Set();
  for (const alert of sortedAlerts) {
    if (!seenTypes.has(alert.type)) {
      seenTypes.add(alert.type);
      oneEach.push(alert);
    }
  }

  const selectedIds = new Set(oneEach.map((a) => a.id));
  const remainder = sortedAlerts.filter((a) => !selectedIds.has(a.id));
  const fill = remainder.slice(0, Math.max(0, limit - oneEach.length));

  return [...oneEach, ...fill];
}

const LIFECYCLE_TYPES = [
  "onboarding_day1",
  "onboarding_day7",
  "onboarding_day14",
  "onboarding_day30",
  "renewal_confident",
  "renewal_reconnect",
  "reengagement_7",
  "reengagement_14",
  "reengagement_28",
];

const TYPE_BADGE_STYLES = {
  follow_prompt: "bg-amber-500/20 text-amber-400 border border-amber-500/30",
  similar_content: "bg-blue-500/20 text-blue-400 border border-blue-500/30",
};

const COMPLIANCE_BADGE_STYLES = {
  green: "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30",
  amber: "bg-amber-500/20 text-amber-400 border border-amber-500/30",
  red: "bg-red-500/20 text-red-400 border border-red-500/30",
};

const PLATFORM_ICONS = {
  linkedin: "💼",
  instagram: "📸",
  twitter: "🐦",
  youtube: "📺",
};

function platformIconFor(alert) {
  const platform = alert.metadata?.source_platform || alert.metadata?.target_platform;
  return PLATFORM_ICONS[platform] || null;
}

function FollowStatusIndicator({ mfdAccountId, platform }) {
  const [status, setStatus] = useState(null); // null = loading, true/false

  useEffect(() => {
    if (!mfdAccountId || !platform) return;
    getFollowStatus(mfdAccountId)
      .then((rows) => {
        const row = rows.find((r) => r.platform === platform);
        setStatus(row ? row.is_following : null);
      })
      .catch(() => setStatus(null));
  }, [mfdAccountId, platform]);

  if (status === null) return null;

  return status ? (
    <span className="text-xs font-medium text-emerald-400">✓ Now following</span>
  ) : (
    <span className="text-xs font-medium text-ce-subtle">✗ Not yet following</span>
  );
}

function BrandContentCard({ alert, onApprove, onReject, onEdit }) {
  const [expanded, setExpanded] = useState(false);
  const [editing, setEditing] = useState(false);
  const [draftContent, setDraftContent] = useState(alert.content);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [dispatched, setDispatched] = useState(false);

  const isLong = alert.content.length > PREVIEW_LENGTH;
  const displayContent =
    expanded || !isLong ? alert.content : alert.content.slice(0, PREVIEW_LENGTH) + "…";

  const platformIcon = platformIconFor(alert);
  const followPlatform = alert.metadata?.target_platform;

  async function handleApprove() {
    setBusy(true);
    setError("");
    try {
      await onApprove(alert.id);
      setDispatched(true);
    } catch (err) {
      setError("Failed to approve — please try again");
    } finally {
      setBusy(false);
    }
  }

  async function handleReject() {
    setBusy(true);
    setError("");
    try {
      await onReject(alert.id);
    } catch (err) {
      setError("Failed to reject — please try again");
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveEdit() {
    setBusy(true);
    setError("");
    try {
      await onEdit(alert.id, draftContent);
      setEditing(false);
    } catch (err) {
      setError("Failed to save edit — please try again");
    } finally {
      setBusy(false);
    }
  }

  function handleCancelEdit() {
    setDraftContent(alert.content);
    setEditing(false);
  }

  if (dispatched) {
    return (
      <div className="bg-ce-card border border-emerald-500/30 rounded-xl p-4 animate-fade-in">
        <p className="text-sm font-medium text-emerald-400">Dispatched ✓</p>
      </div>
    );
  }

  return (
    <div className="bg-ce-card border border-ce-border rounded-xl p-4 space-y-3 hover:shadow-card-hover transition-all">
      <div className="flex items-start justify-between">
        <div className="space-y-1">
          <span className={`inline-block text-xs font-medium px-2 py-0.5 rounded-full ${TYPE_BADGE_STYLES[alert.type] || "bg-slate-500/20 text-slate-400 border border-slate-500/30"}`}>
            {ALERT_TYPE_LABELS[alert.type] || alert.type}
          </span>
          <p className="font-semibold text-white">{alert.mfd_name}</p>
          <div className="flex items-center gap-2 text-xs text-ce-subtle">
            {platformIcon && <span>{platformIcon}</span>}
            {alert.metadata?.post_theme && <span>{alert.metadata.post_theme}</span>}
          </div>
          {alert.type === "follow_prompt" && (
            <FollowStatusIndicator
              mfdAccountId={alert.mfd_account_id}
              platform={followPlatform}
            />
          )}
        </div>
        <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${COMPLIANCE_BADGE_STYLES[alert.compliance_badge] || "bg-slate-500/20 text-slate-400 border border-slate-500/30"}`}>
          {alert.compliance_badge}
        </span>
      </div>

      {editing ? (
        <div className="space-y-2">
          <textarea
            value={draftContent}
            onChange={(e) => setDraftContent(e.target.value)}
            rows={4}
            className="w-full rounded-lg border border-ce-border bg-ce-elevated px-3 py-2 text-sm text-white focus:outline-none focus:ring-1 focus:ring-ce-teal focus:border-ce-teal"
          />
          <div className="flex gap-2">
            <Button variant="primary" size="sm" onClick={handleSaveEdit} disabled={busy}>Save</Button>
            <Button variant="secondary" size="sm" onClick={handleCancelEdit} disabled={busy}>Cancel</Button>
          </div>
        </div>
      ) : (
        <div>
          <p className="text-sm text-ce-muted whitespace-pre-wrap leading-relaxed">{displayContent}</p>
          {isLong && (
            <button
              type="button"
              onClick={() => setExpanded((v) => !v)}
              className="text-xs text-ce-teal hover:underline mt-1"
            >
              {expanded ? "Show less" : "Show more"}
            </button>
          )}
        </div>
      )}

      {!editing && (
        <div className="flex items-center justify-end gap-2 pt-1">
          <Button variant="primary" size="sm" onClick={handleApprove} disabled={busy} loading={busy}>Approve</Button>
          <Button variant="secondary" size="sm" onClick={() => setEditing(true)} disabled={busy}>Edit</Button>
          <Button variant="danger" size="sm" onClick={handleReject} disabled={busy}>Reject</Button>
        </div>
      )}

      {error && <p className="text-xs text-red-400">{error}</p>}
    </div>
  );
}

function LifecycleCard({ alert, onApprove, onReject }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [resolved, setResolved] = useState(false);
  const [expanded, setExpanded] = useState(false);

  async function handleApprove() {
    setBusy(true);
    setError("");
    try {
      await onApprove(alert.id);
      setResolved(true);
    } catch (err) {
      setError("Failed to approve");
    } finally {
      setBusy(false);
    }
  }

  async function handleReject() {
    setBusy(true);
    setError("");
    try {
      await onReject(alert.id);
    } catch (err) {
      setError("Failed to reject");
    } finally {
      setBusy(false);
    }
  }

  if (resolved) {
    return (
      <div className="bg-ce-card border border-emerald-500/30 rounded-lg px-3 py-2 animate-fade-in">
        <p className="text-xs font-medium text-emerald-400">Dispatched ✓</p>
      </div>
    );
  }

  const metrics = formatTriggerMetrics(alert.trigger_metrics);
  const content = alert.content || "";
  const isLong = content.length > PREVIEW_LENGTH;
  const displayContent = expanded || !isLong ? content : content.slice(0, PREVIEW_LENGTH) + "…";

  return (
    <div className="bg-ce-card border border-ce-border rounded-lg px-3 py-2.5 space-y-2 hover:shadow-card-hover transition-all">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-sm font-medium text-white truncate">{alert.mfd_name}</p>
          <p className="text-xs text-ce-subtle">{ALERT_TYPE_LABELS[alert.type] || alert.type}</p>
          {metrics.length > 0 && (
            <p className="text-xs text-ce-subtle truncate">
              {metrics.map((m) => `${m.label}: ${m.value}`).join(" · ")}
            </p>
          )}
        </div>
        {alert.compliance_badge && (
          <span className={`text-xs font-medium px-2 py-0.5 rounded-full shrink-0 ${COMPLIANCE_BADGE_STYLES[alert.compliance_badge] || "bg-slate-500/20 text-slate-400 border border-slate-500/30"}`}>
            {alert.compliance_badge}
          </span>
        )}
      </div>

      {content && (
        <div>
          <p className="text-sm text-ce-muted whitespace-pre-wrap leading-relaxed">{displayContent}</p>
          {isLong && (
            <button
              type="button"
              onClick={() => setExpanded((v) => !v)}
              className="text-xs text-ce-teal hover:underline mt-1"
            >
              {expanded ? "Show less" : "Show more"}
            </button>
          )}
        </div>
      )}

      <div className="flex items-center justify-end gap-2">
        {error && <p className="text-xs text-red-400">{error}</p>}
        <Button variant="primary" size="sm" onClick={handleApprove} disabled={busy}>Approve</Button>
        <Button variant="danger" size="sm" onClick={handleReject} disabled={busy}>Reject</Button>
      </div>
    </div>
  );
}

export default function CalendarPage() {
  const [brandAlerts, setBrandAlerts] = useState(null);
  const [totalBrandPending, setTotalBrandPending] = useState(0);
  const [lifecycleAlerts, setLifecycleAlerts] = useState(null);
  const [totalLifecyclePending, setTotalLifecyclePending] = useState(0);
  const [activeTab, setActiveTab] = useState("all"); // 'all' | 'follow_prompt' | 'similar_content' | 'intelligence'
  const [loadError, setLoadError] = useState("");
  const [rmId, setRmId] = useState(null);

  useEffect(() => {
    setRmId(localStorage.getItem("mfd_id"));
    load();
  }, []);

  function load() {
    setLoadError("");

    Promise.all([
      getAlerts({ status: "pending_approval", type: "follow_prompt" }),
      getAlerts({ status: "pending_approval", type: "similar_content" }),
    ])
      .then(([followPrompts, similarContent]) => {
        const sorted = [...followPrompts, ...similarContent].sort(
          (a, b) => new Date(b.created_at) - new Date(a.created_at)
        );
        setTotalBrandPending(sorted.length);
        const capped = selectDiverse(sorted, BRAND_ALERT_LIMIT).sort(
          (a, b) => new Date(b.created_at) - new Date(a.created_at)
        );
        setBrandAlerts(capped);
      })
      .catch(() => setLoadError("Failed to load brand content queue"));

    getAlerts({ status: "pending_approval" })
      .then((all) => {
        const lifecycle = all
          .filter((a) => LIFECYCLE_TYPES.includes(a.type))
          .sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
        setTotalLifecyclePending(lifecycle.length);
        const capped = selectDiverse(lifecycle, LIFECYCLE_ALERT_LIMIT).sort(
          (a, b) => new Date(b.created_at) - new Date(a.created_at)
        );
        setLifecycleAlerts(capped);
      })
      .catch(() => setLoadError("Failed to load scheduled outreach queue"));
  }

  function removeBrandAlert(alertId) {
    setBrandAlerts((prev) => prev.filter((a) => a.id !== alertId));
  }

  function removeLifecycleAlert(alertId) {
    setLifecycleAlerts((prev) => prev.filter((a) => a.id !== alertId));
  }

  async function handleApproveBrand(alertId) {
    await approveAlert(alertId);
    setTimeout(() => removeBrandAlert(alertId), 800);
  }

  async function handleRejectBrand(alertId) {
    await rejectAlert(alertId);
    removeBrandAlert(alertId);
  }

  async function handleEditBrand(alertId, content) {
    const updated = await editAlert(alertId, content);
    setBrandAlerts((prev) =>
      prev.map((a) => (a.id === alertId ? { ...a, content: updated.content } : a))
    );
  }

  async function handleApproveLifecycle(alertId) {
    await approveAlert(alertId);
    setTimeout(() => removeLifecycleAlert(alertId), 800);
  }

  async function handleRejectLifecycle(alertId) {
    await rejectAlert(alertId);
    removeLifecycleAlert(alertId);
  }

  const filteredBrandAlerts =
    brandAlerts === null
      ? null
      : activeTab === "all"
      ? brandAlerts
      : brandAlerts.filter((a) => a.type === activeTab);

  return (
    <div className="p-6 animate-fade-in">
      <div className="max-w-3xl space-y-8">
        <div>
          <h1 className="text-2xl font-bold text-white">Brand Content Queue</h1>
          <p className="text-ce-muted text-sm mt-1">
            Content from Compoundexpress posts awaiting your approval.
            {totalBrandPending > (brandAlerts?.length ?? 0) &&
              ` Showing ${brandAlerts.length} of ${totalBrandPending} — one of each kind, then most recent.`}
          </p>
        </div>

        <div className="flex gap-2 bg-ce-card border border-ce-border rounded-xl p-1 w-fit flex-wrap">
          {[
            { key: "all", label: "All" },
            { key: "follow_prompt", label: "Follow Prompts" },
            { key: "similar_content", label: "Similar Content" },
            { key: "intelligence", label: "Intelligence" },
          ].map((tab) => (
            <button
              key={tab.key}
              type="button"
              onClick={() => setActiveTab(tab.key)}
              className={`rounded-lg px-3 py-1.5 text-sm font-medium transition-all ${
                activeTab === tab.key
                  ? "bg-ce-teal/20 text-ce-teal border border-ce-teal/30"
                  : "text-ce-muted hover:text-white border border-transparent"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {loadError && <p className="text-sm text-red-400">{loadError}</p>}

        {activeTab === "intelligence" ? (
          rmId && <IntelligenceDigestWidget rmId={rmId} mode="full" />
        ) : (
          <>
            {filteredBrandAlerts === null ? (
              <p className="text-sm text-ce-subtle">Loading brand content...</p>
            ) : filteredBrandAlerts.length === 0 ? (
              <p className="text-sm text-ce-subtle">No brand content pending right now.</p>
            ) : (
              <div className="space-y-4">
                {filteredBrandAlerts.map((alert) => (
                  <BrandContentCard
                    key={alert.id}
                    alert={alert}
                    onApprove={handleApproveBrand}
                    onReject={handleRejectBrand}
                    onEdit={handleEditBrand}
                  />
                ))}
              </div>
            )}

            <div className="space-y-3 border-t border-ce-border pt-6">
              <div>
                <h2 className="text-lg font-semibold text-white">Scheduled Outreach</h2>
                <p className="text-ce-muted text-sm">
                  Pending onboarding, renewal, and re-engagement nudges.
                  {totalLifecyclePending > (lifecycleAlerts?.length ?? 0) &&
                    ` Showing ${lifecycleAlerts.length} of ${totalLifecyclePending} — one of each kind, then most recent.`}
                </p>
              </div>

              {lifecycleAlerts === null ? (
                <p className="text-sm text-ce-subtle">Loading scheduled outreach...</p>
              ) : lifecycleAlerts.length === 0 ? (
                <p className="text-sm text-ce-subtle">No scheduled outreach pending right now.</p>
              ) : (
                <div className="space-y-2">
                  {lifecycleAlerts.map((alert) => (
                    <LifecycleCard
                      key={alert.id}
                      alert={alert}
                      onApprove={handleApproveLifecycle}
                      onReject={handleRejectLifecycle}
                    />
                  ))}
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
