"use client";

import { useEffect, useState } from "react";
import {
  getAlerts,
  approveAlert,
  rejectAlert,
  editAlert,
  getFollowStatus,
} from "@/lib/api";
import { ALERT_TYPE_LABELS, BADGE_STYLES } from "@/lib/alertLabels";
import { formatTriggerMetrics } from "@/lib/triggerMetrics";
import IntelligenceDigestWidget from "@/components/IntelligenceDigestWidget";

const PREVIEW_LENGTH = 180;

const BRAND_TYPES = ["follow_prompt", "similar_content"];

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
  follow_prompt: "bg-amber-100 text-amber-800",
  similar_content: "bg-blue-100 text-blue-800",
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
    <span className="text-xs font-medium text-green-700">✓ Now following</span>
  ) : (
    <span className="text-xs font-medium text-gray-500">✗ Not yet following</span>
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
      <div className="bg-white rounded-lg border border-green-200 p-4">
        <p className="text-sm font-medium text-green-700">Dispatched ✓</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg border border-gray-200 p-4 space-y-3">
      <div className="flex items-start justify-between">
        <div className="space-y-1">
          <span
            className={`inline-block text-xs font-medium px-2 py-0.5 rounded-full ${
              TYPE_BADGE_STYLES[alert.type] || "bg-gray-100 text-gray-800"
            }`}
          >
            {ALERT_TYPE_LABELS[alert.type] || alert.type}
          </span>
          <p className="font-semibold text-gray-900">{alert.mfd_name}</p>
          <div className="flex items-center gap-2 text-xs text-gray-500">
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
        <span
          className={`text-xs font-medium px-2 py-0.5 rounded-full ${
            BADGE_STYLES[alert.compliance_badge] || "bg-gray-100 text-gray-800"
          }`}
        >
          {alert.compliance_badge}
        </span>
      </div>

      {editing ? (
        <div className="space-y-2">
          <textarea
            value={draftContent}
            onChange={(e) => setDraftContent(e.target.value)}
            rows={4}
            className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <div className="flex gap-2">
            <button
              type="button"
              onClick={handleSaveEdit}
              disabled={busy}
              className="rounded-md bg-blue-600 text-white px-3 py-1.5 text-sm font-medium hover:bg-blue-700 disabled:opacity-50 transition-colors"
            >
              Save
            </button>
            <button
              type="button"
              onClick={handleCancelEdit}
              disabled={busy}
              className="rounded-md bg-gray-100 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-200 transition-colors"
            >
              Cancel
            </button>
          </div>
        </div>
      ) : (
        <div>
          <p className="text-sm text-gray-700 whitespace-pre-wrap">{displayContent}</p>
          {isLong && (
            <button
              type="button"
              onClick={() => setExpanded((v) => !v)}
              className="text-xs text-blue-600 hover:underline mt-1"
            >
              {expanded ? "Show less" : "Show more"}
            </button>
          )}
        </div>
      )}

      {!editing && (
        <div className="flex items-center justify-end gap-2 pt-1">
          <button
            type="button"
            onClick={handleApprove}
            disabled={busy}
            className="rounded-md bg-blue-600 text-white px-3 py-1.5 text-sm font-medium hover:bg-blue-700 disabled:opacity-50 transition-colors"
          >
            Approve
          </button>
          <button
            type="button"
            onClick={() => setEditing(true)}
            disabled={busy}
            className="rounded-md bg-gray-100 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-200 disabled:opacity-50 transition-colors"
          >
            Edit
          </button>
          <button
            type="button"
            onClick={handleReject}
            disabled={busy}
            className="rounded-md bg-red-50 px-3 py-1.5 text-sm font-medium text-red-600 hover:bg-red-100 disabled:opacity-50 transition-colors"
          >
            Reject
          </button>
        </div>
      )}

      {error && <p className="text-xs text-red-600">{error}</p>}
    </div>
  );
}

function LifecycleCard({ alert, onApprove, onReject }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [resolved, setResolved] = useState(false);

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
      <div className="bg-white rounded-md border border-green-200 px-3 py-2">
        <p className="text-xs font-medium text-green-700">Dispatched ✓</p>
      </div>
    );
  }

  const metrics = formatTriggerMetrics(alert.trigger_metrics);

  return (
    <div className="bg-white rounded-md border border-gray-200 px-3 py-2 flex items-center justify-between gap-3">
      <div className="min-w-0">
        <p className="text-sm font-medium text-gray-900 truncate">{alert.mfd_name}</p>
        <p className="text-xs text-gray-500">{ALERT_TYPE_LABELS[alert.type] || alert.type}</p>
        {metrics.length > 0 && (
          <p className="text-xs text-gray-400 truncate">
            {metrics.map((m) => `${m.label}: ${m.value}`).join(" · ")}
          </p>
        )}
      </div>
      <div className="flex items-center gap-2 shrink-0">
        {error && <p className="text-xs text-red-600">{error}</p>}
        <button
          type="button"
          onClick={handleApprove}
          disabled={busy}
          className="rounded-md bg-blue-600 text-white px-2.5 py-1 text-xs font-medium hover:bg-blue-700 disabled:opacity-50 transition-colors"
        >
          Approve
        </button>
        <button
          type="button"
          onClick={handleReject}
          disabled={busy}
          className="rounded-md bg-red-50 px-2.5 py-1 text-xs font-medium text-red-600 hover:bg-red-100 disabled:opacity-50 transition-colors"
        >
          Reject
        </button>
      </div>
    </div>
  );
}

export default function CalendarPage() {
  const [brandAlerts, setBrandAlerts] = useState(null);
  const [lifecycleAlerts, setLifecycleAlerts] = useState(null);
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
        const combined = [...followPrompts, ...similarContent].sort(
          (a, b) => new Date(b.created_at) - new Date(a.created_at)
        );
        setBrandAlerts(combined);
      })
      .catch(() => setLoadError("Failed to load brand content queue"));

    getAlerts({ status: "pending_approval" })
      .then((all) => {
        const lifecycle = all.filter((a) => LIFECYCLE_TYPES.includes(a.type));
        setLifecycleAlerts(lifecycle);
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
    <div className="max-w-3xl space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-gray-900">Brand Content Queue</h1>
        <p className="text-sm text-gray-500">
          Content from Compoundexpress posts awaiting your approval.
        </p>
      </div>

      <div className="flex gap-2">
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
            className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
              activeTab === tab.key
                ? "bg-blue-600 text-white"
                : "bg-gray-100 text-gray-700 hover:bg-gray-200"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {loadError && <p className="text-sm text-red-600">{loadError}</p>}

      {activeTab === "intelligence" ? (
        rmId && <IntelligenceDigestWidget rmId={rmId} mode="full" />
      ) : (
        <>
          {filteredBrandAlerts === null ? (
            <p className="text-sm text-gray-500">Loading brand content...</p>
          ) : filteredBrandAlerts.length === 0 ? (
            <p className="text-sm text-gray-500">No brand content pending right now.</p>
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

          <div className="space-y-3 border-t border-gray-200 pt-6">
            <div>
              <h2 className="text-lg font-semibold text-gray-900">Scheduled Outreach</h2>
              <p className="text-sm text-gray-500">
                Pending onboarding, renewal, and re-engagement nudges.
              </p>
            </div>

            {lifecycleAlerts === null ? (
              <p className="text-sm text-gray-500">Loading scheduled outreach...</p>
            ) : lifecycleAlerts.length === 0 ? (
              <p className="text-sm text-gray-500">No scheduled outreach pending right now.</p>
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
  );
}
