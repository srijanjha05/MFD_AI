"use client";

import { useEffect, useState } from "react";
import { getAlerts, approveAlert, rejectAlert, editAlert } from "@/lib/api";
import { ALERT_TYPE_LABELS, BADGE_STYLES, PLATFORM_LABELS, PURPOSE_LABELS } from "@/lib/alertLabels";
import { formatTriggerMetrics } from "@/lib/triggerMetrics";
import IntelligenceDigestWidget from "@/components/IntelligenceDigestWidget";

const CHANNEL_LABELS = {
  email: "📧 Email",
  whatsapp: "💬 WhatsApp",
};

const PREVIEW_LENGTH = 150;
const DASHBOARD_ALERT_LIMIT = 20;

// audit_load_test is Day 5 test-harness residue (no template, no label) —
// locked from deletion by the immutable rm_action_log FK, so it's filtered
// out here instead.
const EXCLUDED_TYPES = new Set(["audit_load_test"]);

// Picks at most one alert per distinct type first (so every kind of alert
// is represented on a cluttered dashboard), then fills any remaining slots
// up to the limit with the next-highest-priority alerts of any type.
function selectForDashboard(sortedAlerts, limit) {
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

  return [...oneEach, ...fill].sort((a, b) => (a.priority ?? 3) - (b.priority ?? 3));
}

function AlertCard({ alert, onApprove, onReject, onEdit }) {
  const [expanded, setExpanded] = useState(false);
  const [editing, setEditing] = useState(false);
  const [draftContent, setDraftContent] = useState(alert.content);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [dispatched, setDispatched] = useState(false);

  const isLong = alert.content.length > PREVIEW_LENGTH;
  const displayContent =
    expanded || !isLong ? alert.content : alert.content.slice(0, PREVIEW_LENGTH) + "…";

  const metrics = formatTriggerMetrics(alert.trigger_metrics);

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
        <div>
          <p className="font-semibold text-gray-900">{alert.mfd_name}</p>
          <p className="text-sm text-gray-500">
            {ALERT_TYPE_LABELS[alert.type] || alert.type}
          </p>
          <p className="text-xs text-gray-400 mt-0.5">
            {PURPOSE_LABELS[alert.purpose] || PURPOSE_LABELS.rm_internal}
          </p>
          {alert.metadata?.target_platform && (
            <span className="inline-block mt-1 text-xs font-medium px-2 py-0.5 rounded-full bg-blue-100 text-blue-800">
              {PLATFORM_LABELS[alert.metadata.target_platform] || alert.metadata.target_platform}
            </span>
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

      {alert.requires_customisation && (
        <div className="bg-amber-50 border border-amber-200 text-amber-800 text-xs rounded-md px-3 py-2">
          ⚠️ This message requires personalisation before sending — edit before approving
        </div>
      )}

      {metrics.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {metrics.map((m) => (
            <span
              key={m.label}
              className="inline-flex items-center gap-1 rounded-md bg-gray-100 text-gray-700 text-xs px-2 py-0.5"
            >
              <span className="text-gray-500">{m.label}:</span>
              <span className="font-semibold">{m.value}</span>
            </span>
          ))}
        </div>
      )}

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

      <div className="flex items-center justify-between pt-1">
        <span className="text-xs text-gray-500">
          {CHANNEL_LABELS[alert.channel] || alert.channel}
        </span>
        {!editing && (
          <div className="flex gap-2">
            <button
              type="button"
              onClick={handleApprove}
              disabled={busy}
              className={
                alert.requires_customisation
                  ? "rounded-md border border-gray-300 bg-white px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50 transition-colors"
                  : "rounded-md bg-blue-600 text-white px-3 py-1.5 text-sm font-medium hover:bg-blue-700 disabled:opacity-50 transition-colors"
              }
            >
              Approve
            </button>
            <button
              type="button"
              onClick={() => setEditing(true)}
              disabled={busy}
              className={
                alert.requires_customisation
                  ? "rounded-md bg-indigo-600 text-white px-3 py-1.5 text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 transition-colors"
                  : "rounded-md bg-gray-100 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-200 disabled:opacity-50 transition-colors"
              }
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
      </div>

      {error && <p className="text-xs text-red-600">{error}</p>}
    </div>
  );
}

export default function DashboardPage() {
  const [alerts, setAlerts] = useState(null);
  const [totalPending, setTotalPending] = useState(0);
  const [loadError, setLoadError] = useState("");
  const [rmId, setRmId] = useState(null);

  useEffect(() => {
    setRmId(localStorage.getItem("mfd_id"));
    load();
  }, []);

  function load() {
    setLoadError("");
    getAlerts({ status: "pending_approval" })
      .then((data) => {
        const eligible = data.filter((a) => !EXCLUDED_TYPES.has(a.type));
        const sorted = [...eligible].sort((a, b) => (a.priority ?? 3) - (b.priority ?? 3));
        setTotalPending(eligible.length);
        setAlerts(selectForDashboard(sorted, DASHBOARD_ALERT_LIMIT));
      })
      .catch(() => setLoadError("Failed to load alerts"));
  }

  function removeAlert(alertId) {
    setAlerts((prev) => prev.filter((a) => a.id !== alertId));
  }

  async function handleApprove(alertId) {
    await approveAlert(alertId);
    setTimeout(() => removeAlert(alertId), 800);
  }

  async function handleReject(alertId) {
    await rejectAlert(alertId);
    removeAlert(alertId);
  }

  async function handleEdit(alertId, content) {
    const updated = await editAlert(alertId, content);
    setAlerts((prev) =>
      prev.map((a) => (a.id === alertId ? { ...a, content: updated.content } : a))
    );
  }

  if (alerts === null) {
    return <p className="text-sm text-gray-500">Loading alerts...</p>;
  }

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-gray-900">Today&apos;s Alerts</h1>
        <p className="text-sm text-gray-500">
          Showing {alerts.length} of {totalPending} pending alert{totalPending === 1 ? "" : "s"} across your book
          {totalPending > alerts.length ? " — one of each kind, then highest priority" : ""}.
        </p>
      </div>

      {loadError && <p className="text-sm text-red-600">{loadError}</p>}

      {alerts.length === 0 && !loadError && (
        <p className="text-sm text-gray-500">
          No pending alerts right now — you&apos;re all caught up.
        </p>
      )}

      <div className="space-y-4">
        {alerts.map((alert) => (
          <AlertCard
            key={alert.id}
            alert={alert}
            onApprove={handleApprove}
            onReject={handleReject}
            onEdit={handleEdit}
          />
        ))}
      </div>

      {rmId && (
        <div className="border-t border-gray-200 pt-6">
          <IntelligenceDigestWidget rmId={rmId} mode="widget" />
        </div>
      )}
    </div>
  );
}
