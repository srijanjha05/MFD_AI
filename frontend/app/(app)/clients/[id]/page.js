"use client";

import { useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import {
  getMfdAccount,
  getAlerts,
  complianceCheck,
  createManualAlert,
  getFollowStatus,
  updateFollowStatus,
} from "@/lib/api";
import { ALERT_TYPE_LABELS } from "@/lib/alertLabels";
import { formatTriggerMetrics } from "@/lib/triggerMetrics";
import Card from "@/components/ui/Card";
import Button from "@/components/ui/Button";

const HEALTH_STYLES = {
  green: "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30",
  amber: "bg-amber-500/20 text-amber-400 border border-amber-500/30",
  red: "bg-red-500/20 text-red-400 border border-red-500/30",
};

const COMPLIANCE_BADGE_STYLES = {
  green: "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30",
  amber: "bg-amber-500/20 text-amber-400 border border-amber-500/30",
  red: "bg-red-500/20 text-red-400 border border-red-500/30",
};

const PLATFORM_LABELS = {
  linkedin: "LinkedIn",
  instagram: "Instagram",
  twitter: "Twitter/X",
  youtube: "YouTube",
};

const PLATFORM_ORDER = ["linkedin", "instagram", "twitter", "youtube"];

function SectionCard({ title, children }) {
  return (
    <Card className="p-4">
      {title && <h2 className="text-sm font-semibold text-white mb-3">{title}</h2>}
      {children}
    </Card>
  );
}

function FeatureFlag({ label, used }) {
  return (
    <div className="flex items-center gap-2 text-sm">
      <span className={used ? "text-emerald-400" : "text-ce-subtle"}>{used ? "✓" : "✗"}</span>
      <span className="text-ce-muted">{label}</span>
    </div>
  );
}

function OutreachComposer({ mfdAccountId, mfdName, channel }) {
  const [content, setContent] = useState("");
  const [badge, setBadge] = useState(null);
  const [checking, setChecking] = useState(false);
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState("");
  const debounceRef = useRef(null);

  useEffect(() => {
    if (!content.trim()) {
      setBadge(null);
      return;
    }

    setChecking(true);
    if (debounceRef.current) clearTimeout(debounceRef.current);

    debounceRef.current = setTimeout(() => {
      complianceCheck(content, { mfd_name: mfdName })
        .then((res) => setBadge(res.compliance_badge))
        .catch(() => setBadge(null))
        .finally(() => setChecking(false));
    }, 500);

    return () => clearTimeout(debounceRef.current);
  }, [content, mfdName]);

  async function handleSend() {
    setSending(true);
    setError("");
    try {
      await createManualAlert(mfdAccountId, content, channel);
      setSent(true);
      setContent("");
      setBadge(null);
    } catch (err) {
      setError("Failed to queue message — please try again");
    } finally {
      setSending(false);
    }
  }

  return (
    <SectionCard title="Manual outreach">
      <textarea
        value={content}
        onChange={(e) => {
          setContent(e.target.value);
          setSent(false);
        }}
        rows={4}
        placeholder="Write a custom message to this MFD..."
        className="w-full rounded-lg border border-ce-border bg-ce-elevated px-3 py-2 text-sm text-white placeholder-ce-subtle focus:outline-none focus:ring-1 focus:ring-ce-teal focus:border-ce-teal"
      />
      <div className="flex items-center justify-between mt-3">
        <div className="flex items-center gap-2">
          {checking && <span className="text-xs text-ce-subtle">Checking...</span>}
          {!checking && badge && (
            <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${COMPLIANCE_BADGE_STYLES[badge] || "bg-slate-500/20 text-slate-400 border border-slate-500/30"}`}>
              {badge}
            </span>
          )}
        </div>
        <Button variant="primary" onClick={handleSend} disabled={!content.trim() || badge === "red" || sending} loading={sending}>
          {sending ? "Sending..." : "Send"}
        </Button>
      </div>
      {sent && <p className="text-xs text-emerald-400 mt-2">Queued for approval ✓</p>}
      {error && <p className="text-xs text-red-400 mt-2">{error}</p>}
    </SectionCard>
  );
}

function SocialFollowing({ mfdAccountId }) {
  const [statuses, setStatuses] = useState(null);
  const [error, setError] = useState("");
  const [updatingPlatform, setUpdatingPlatform] = useState(null);

  useEffect(() => {
    load();
  }, [mfdAccountId]);

  function load() {
    getFollowStatus(mfdAccountId)
      .then(setStatuses)
      .catch(() => setError("Failed to load social following status"));
  }

  async function handleMarkFollowing(platform) {
    setUpdatingPlatform(platform);
    try {
      await updateFollowStatus(mfdAccountId, platform, true);
      load();
    } catch (err) {
      setError("Failed to update follow status — please try again");
    } finally {
      setUpdatingPlatform(null);
    }
  }

  if (error) {
    return (
      <SectionCard title="Social following status">
        <p className="text-sm text-red-400">{error}</p>
      </SectionCard>
    );
  }

  if (statuses === null) {
    return (
      <SectionCard title="Social following status">
        <p className="text-sm text-ce-subtle">Loading...</p>
      </SectionCard>
    );
  }

  const byPlatform = {};
  for (const s of statuses) {
    byPlatform[s.platform] = s;
  }

  return (
    <SectionCard title="Social following status">
      <div className="divide-y divide-ce-border">
        {PLATFORM_ORDER.map((platform) => {
          const status = byPlatform[platform];
          const isFollowing = status?.is_following || false;
          return (
            <div key={platform} className="py-2 flex items-center justify-between text-sm">
              <div className="flex items-center gap-2">
                <span className={isFollowing ? "text-emerald-400" : "text-ce-subtle"}>
                  {isFollowing ? "✓" : "✗"}
                </span>
                <span className="text-ce-muted">{PLATFORM_LABELS[platform]}</span>
                <span className="text-ce-subtle">{isFollowing ? "Following" : "Not following"}</span>
              </div>
              {!isFollowing && (
                <Button variant="secondary" size="sm" onClick={() => handleMarkFollowing(platform)} disabled={updatingPlatform === platform} loading={updatingPlatform === platform}>
                  {updatingPlatform === platform ? "Updating..." : "Mark as Following"}
                </Button>
              )}
            </div>
          );
        })}
      </div>
    </SectionCard>
  );
}

export default function MfdProfilePage() {
  const { id } = useParams();
  const [account, setAccount] = useState(null);
  const [alerts, setAlerts] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getMfdAccount(id)
      .then(setAccount)
      .catch(() => setError("Failed to load MFD account"));
    getAlerts({ mfd_account_id: id })
      .then((data) => setAlerts(data.slice(0, 10)))
      .catch(() => setAlerts([]));
  }, [id]);

  if (error) {
    return (
      <div className="p-6">
        <p className="text-sm text-red-400">{error}</p>
      </div>
    );
  }

  if (!account) {
    return (
      <div className="p-6">
        <p className="text-sm text-ce-subtle">Loading profile...</p>
      </div>
    );
  }

  const usage = account.usage || {};

  return (
    <div className="p-6 animate-fade-in">
      <div className="max-w-3xl space-y-6">
        {/* Section 1 — header */}
        <Card className="p-4">
          <div className="flex items-start justify-between">
            <div>
              <h1 className="text-2xl font-bold text-white">{account.mfd_name}</h1>
              <p className="text-ce-muted text-sm">RM: {account.rm_name}</p>
            </div>
            <div className="flex gap-2">
              <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-slate-500/20 text-slate-400 border border-slate-500/30 capitalize">
                {account.subscription_tier} · {account.subscription_status}
              </span>
              <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${HEALTH_STYLES[account.health_status] || "bg-slate-500/20 text-slate-400 border border-slate-500/30"}`}>
                Score: {account.engagement_score}
              </span>
            </div>
          </div>
        </Card>

        {/* Section 2 — usage summary */}
        <SectionCard title="Usage summary">
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 text-sm">
            <div>
              <p className="text-ce-subtle">Logins (7d / 14d / 28d)</p>
              <p className="text-white font-medium">
                {usage.login_count_7d ?? "—"} / {usage.login_count_14d ?? "—"} / {usage.login_count_28d ?? "—"}
              </p>
            </div>
            <div>
              <p className="text-ce-subtle">Transactions (7d)</p>
              <p className="text-white font-medium">{usage.transaction_count_7d ?? "—"}</p>
            </div>
            <div>
              <p className="text-ce-subtle">Transaction value (7d)</p>
              <p className="text-white font-medium">
                {usage.transaction_value_7d != null ? `₹${usage.transaction_value_7d.toLocaleString("en-IN")}` : "—"}
              </p>
            </div>
            <div>
              <p className="text-ce-subtle">AI assistant uses (7d)</p>
              <p className="text-white font-medium">{usage.ai_usage_count_7d ?? "—"}</p>
            </div>
            <div>
              <p className="text-ce-subtle">NFT feature uses (7d)</p>
              <p className="text-white font-medium">{usage.nft_usage_count_7d ?? "—"}</p>
            </div>
          </div>

          <div className="mt-4">
            <p className="text-ce-subtle text-sm mb-1">Top AI search queries</p>
            <div className="flex flex-wrap gap-2">
              {(usage.top_ai_search_queries || []).length === 0 && (
                <p className="text-sm text-ce-subtle">No queries recorded</p>
              )}
              {(usage.top_ai_search_queries || []).map((q, i) => (
                <span key={i} className="bg-ce-elevated text-ce-muted text-xs rounded-full px-3 py-1">
                  {q}
                </span>
              ))}
            </div>
          </div>

          <div className="mt-4 flex gap-6">
            <FeatureFlag label="AI Assistant" used={usage.has_used_ai_assistant} />
            <FeatureFlag label="NFT Feature" used={usage.has_used_nft_feature} />
          </div>
        </SectionCard>

        {/* Section 3 — alert history */}
        <SectionCard title="Alert history">
          {alerts === null && <p className="text-sm text-ce-subtle">Loading...</p>}
          {alerts && alerts.length === 0 && (
            <p className="text-sm text-ce-subtle">No alerts for this MFD yet.</p>
          )}
          {alerts && alerts.length > 0 && (
            <div className="divide-y divide-ce-border">
              {alerts.map((alert) => {
                const metrics = formatTriggerMetrics(alert.trigger_metrics);
                return (
                  <div key={alert.id} className="py-2 flex items-center justify-between text-sm gap-3">
                    <div className="min-w-0">
                      <p className="text-white font-medium">
                        {ALERT_TYPE_LABELS[alert.type] || alert.type}
                      </p>
                      <p className="text-ce-subtle text-xs">
                        {new Date(alert.created_at).toLocaleDateString()}
                      </p>
                      {metrics.length > 0 && (
                        <p className="text-xs text-ce-subtle mt-0.5">
                          {metrics.map((m) => `${m.label}: ${m.value}`).join(" · ")}
                        </p>
                      )}
                    </div>
                    <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-ce-elevated text-ce-muted capitalize shrink-0">
                      {alert.status.replace(/_/g, " ")}
                    </span>
                  </div>
                );
              })}
            </div>
          )}
        </SectionCard>

        {/* Section 4 — recommended next action */}
        <SectionCard title="AI-recommended next action">
          <p className="text-sm text-ce-muted">{account.next_action}</p>
        </SectionCard>

        {/* Section 5 — manual outreach composer */}
        <OutreachComposer
          mfdAccountId={account.id}
          mfdName={account.mfd_name}
          channel={account.preferred_channel}
        />

        {/* Section 6 — social following status */}
        <SocialFollowing mfdAccountId={account.id} />
      </div>
    </div>
  );
}
