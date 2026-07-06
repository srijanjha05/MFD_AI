"use client";

import { useEffect, useState } from "react";
import { getAlerts, approveAlert, rejectAlert, editAlert } from "@/lib/api";
import { ALERT_TYPE_LABELS, PLATFORM_LABELS, PURPOSE_LABELS } from "@/lib/alertLabels";
import { formatTriggerMetrics } from "@/lib/triggerMetrics";
import IntelligenceDigestWidget from "@/components/IntelligenceDigestWidget";
import StatCard from "@/components/ui/StatCard";
import Badge from "@/components/ui/Badge";
import Button from "@/components/ui/Button";
import EmptyState from "@/components/ui/EmptyState";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { Bell, PencilLine, CheckCircle2, Inbox } from "lucide-react";

const CHANNEL_LABELS = {
  email: "📧 Email",
  whatsapp: "💬 WhatsApp",
};

const COMPLIANCE_BADGE_VARIANT = {
  green: "positive",
  amber: "warning",
  red: "negative",
};

function alertBadgeVariant(type) {
  if (type === "payment_risk") return "payment_risk";
  if (type === "using_not_paying") return "using_not_paying";
  if (type === "follow_prompt") return "follow_prompt";
  if (type === "similar_content") return "similar_content";
  if (type?.startsWith("onboarding")) return "onboarding";
  if (type?.startsWith("renewal")) return "renewal";
  if (type?.startsWith("reengagement")) return "reengagement";
  return "neutral";
}

function priorityBorderColor(priority) {
  if (priority === 1) return "border-l-red-500";
  if (priority === 2) return "border-l-amber-500";
  return "border-l-ce-teal";
}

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
      <div className="bg-ce-card border border-emerald-500/30 rounded-xl p-4 animate-fade-in">
        <p className="text-sm font-medium text-emerald-400 flex items-center gap-2">
          <CheckCircle2 size={16} /> Dispatched
        </p>
      </div>
    );
  }

  return (
    <div
      className={`bg-ce-card border border-ce-border rounded-xl overflow-hidden hover:shadow-card-hover transition-all duration-200 border-l-4 ${priorityBorderColor(alert.priority)}`}
    >
      <div className="p-5 space-y-3">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-white font-semibold">{alert.mfd_name}</p>
            <p className="text-ce-subtle text-xs mt-0.5">
              {PURPOSE_LABELS[alert.purpose] || PURPOSE_LABELS.rm_internal}
            </p>
            <div className="flex items-center gap-2 mt-1.5 flex-wrap">
              <Badge variant={alertBadgeVariant(alert.type)}>{ALERT_TYPE_LABELS[alert.type] || alert.type}</Badge>
              {alert.metadata?.target_platform && (
                <Badge variant="neutral">{PLATFORM_LABELS[alert.metadata.target_platform] || alert.metadata.target_platform}</Badge>
              )}
            </div>
          </div>
          <Badge variant={COMPLIANCE_BADGE_VARIANT[alert.compliance_badge] || "neutral"}>{alert.compliance_badge}</Badge>
        </div>

        {alert.requires_customisation && (
          <div className="bg-amber-500/10 border border-amber-500/30 text-amber-400 text-xs rounded-md px-3 py-2">
            ⚠ This message requires personalisation before sending — edit before approving
          </div>
        )}

        {metrics.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {metrics.map((m) => (
              <span key={m.label} className="inline-flex items-center gap-1 rounded-md bg-ce-elevated text-ce-muted text-xs px-2 py-0.5">
                <span className="text-ce-subtle">{m.label}:</span>
                <span className="font-semibold text-white">{m.value}</span>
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
              className="w-full rounded-md border border-ce-border bg-ce-elevated px-3 py-2 text-sm text-white focus:outline-none focus:ring-1 focus:ring-ce-teal focus:border-ce-teal"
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

        <div className="flex items-center justify-between pt-1">
          <span className="text-xs text-ce-subtle">{CHANNEL_LABELS[alert.channel] || alert.channel}</span>
          {!editing && (
            <div className="flex gap-2">
              <Button variant={alert.requires_customisation ? "secondary" : "primary"} size="sm" onClick={handleApprove} disabled={busy} loading={busy}>
                Approve
              </Button>
              <Button variant="outline" size="sm" onClick={() => setEditing(true)} disabled={busy} icon={PencilLine}>
                Edit
              </Button>
              <Button variant="danger" size="sm" onClick={handleReject} disabled={busy}>
                Reject
              </Button>
            </div>
          )}
        </div>

        {error && <p className="text-xs text-red-400">{error}</p>}
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const [alerts, setAlerts] = useState(null);
  const [totalPending, setTotalPending] = useState(0);
  const [loadError, setLoadError] = useState("");
  const [rmId, setRmId] = useState(null);
  const [dispatchedCount, setDispatchedCount] = useState(0);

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
    setDispatchedCount((c) => c + 1);
    setTimeout(() => removeAlert(alertId), 800);
  }

  async function handleReject(alertId) {
    await rejectAlert(alertId);
    removeAlert(alertId);
  }

  async function handleEdit(alertId, content) {
    const updated = await editAlert(alertId, content);
    setAlerts((prev) => prev.map((a) => (a.id === alertId ? { ...a, content: updated.content } : a)));
  }

  if (alerts === null) {
    return (
      <div className="p-6 space-y-4">
        <div className="h-7 w-48 bg-ce-elevated rounded-lg animate-pulse" />
        <div className="grid grid-cols-3 gap-4">
          <CardSkeleton />
          <CardSkeleton />
          <CardSkeleton />
        </div>
      </div>
    );
  }

  const needsPersonalisation = alerts.filter((a) => a.requires_customisation).length;

  return (
    <div className="p-6 space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-white">Today&apos;s Alerts</h1>
        <p className="text-ce-muted text-sm mt-1">
          Showing {alerts.length} of {totalPending} pending alert{totalPending === 1 ? "" : "s"} across your book
          {totalPending > alerts.length ? " — one of each kind, then highest priority" : ""}.
        </p>
      </div>

      <div className="grid grid-cols-3 gap-4">
        <StatCard
          title="Pending Alerts"
          value={alerts.length}
          subtitle={totalPending > alerts.length ? `${totalPending} total in queue` : undefined}
          icon={Bell}
        />
        <StatCard title="Needs Personalisation" value={needsPersonalisation} icon={PencilLine} />
        <StatCard title="Dispatched This Session" value={dispatchedCount} icon={CheckCircle2} />
      </div>

      {loadError && <p className="text-sm text-red-400">{loadError}</p>}

      {alerts.length === 0 && !loadError && (
        <EmptyState icon={Inbox} title="All caught up" description="No pending alerts right now." />
      )}

      <div className="grid grid-cols-3 gap-6">
        <div className="col-span-2 space-y-4">
          {alerts.map((alert) => (
            <AlertCard key={alert.id} alert={alert} onApprove={handleApprove} onReject={handleReject} onEdit={handleEdit} />
          ))}
        </div>

        {rmId && (
          <div className="col-span-1">
            <IntelligenceDigestWidget rmId={rmId} mode="widget" />
          </div>
        )}
      </div>
    </div>
  );
}
