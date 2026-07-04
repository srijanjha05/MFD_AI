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
import { ALERT_TYPE_LABELS, BADGE_STYLES } from "@/lib/alertLabels";
import { formatTriggerMetrics } from "@/lib/triggerMetrics";

const HEALTH_STYLES = {
  green: "bg-green-100 text-green-800",
  amber: "bg-amber-100 text-amber-800",
  red: "bg-red-100 text-red-800",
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
    <section className="bg-white rounded-lg border border-gray-200 p-4">
      {title && <h2 className="text-sm font-semibold text-gray-900 mb-3">{title}</h2>}
      {children}
    </section>
  );
}

function FeatureFlag({ label, used }) {
  return (
    <div className="flex items-center gap-2 text-sm">
      <span className={used ? "text-green-600" : "text-gray-400"}>{used ? "✓" : "✗"}</span>
      <span className="text-gray-700">{label}</span>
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
        className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
      />
      <div className="flex items-center justify-between mt-3">
        <div className="flex items-center gap-2">
          {checking && <span className="text-xs text-gray-400">Checking...</span>}
          {!checking && badge && (
            <span
              className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                BADGE_STYLES[badge] || "bg-gray-100 text-gray-800"
              }`}
            >
              {badge}
            </span>
          )}
        </div>
        <button
          type="button"
          onClick={handleSend}
          disabled={!content.trim() || badge === "red" || sending}
          className="rounded-md bg-blue-600 text-white px-4 py-2 text-sm font-medium hover:bg-blue-700 disabled:opacity-50 transition-colors"
        >
          {sending ? "Sending..." : "Send"}
        </button>
      </div>
      {sent && <p className="text-xs text-green-600 mt-2">Queued for approval ✓</p>}
      {error && <p className="text-xs text-red-600 mt-2">{error}</p>}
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
        <p className="text-sm text-red-600">{error}</p>
      </SectionCard>
    );
  }

  if (statuses === null) {
    return (
      <SectionCard title="Social following status">
        <p className="text-sm text-gray-500">Loading...</p>
      </SectionCard>
    );
  }

  const byPlatform = {};
  for (const s of statuses) {
    byPlatform[s.platform] = s;
  }

  return (
    <SectionCard title="Social following status">
      <div className="divide-y divide-gray-100">
        {PLATFORM_ORDER.map((platform) => {
          const status = byPlatform[platform];
          const isFollowing = status?.is_following || false;
          return (
            <div key={platform} className="py-2 flex items-center justify-between text-sm">
              <div className="flex items-center gap-2">
                <span className={isFollowing ? "text-green-600" : "text-gray-400"}>
                  {isFollowing ? "✓" : "✗"}
                </span>
                <span className="text-gray-700">{PLATFORM_LABELS[platform]}</span>
                <span className="text-gray-500">{isFollowing ? "Following" : "Not following"}</span>
              </div>
              {!isFollowing && (
                <button
                  type="button"
                  onClick={() => handleMarkFollowing(platform)}
                  disabled={updatingPlatform === platform}
                  className="rounded-md bg-gray-100 px-3 py-1 text-xs font-medium text-gray-700 hover:bg-gray-200 disabled:opacity-50 transition-colors"
                >
                  {updatingPlatform === platform ? "Updating..." : "Mark as Following"}
                </button>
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
    return <p className="text-sm text-red-600">{error}</p>;
  }

  if (!account) {
    return <p className="text-sm text-gray-500">Loading profile...</p>;
  }

  const usage = account.usage || {};

  return (
    <div className="max-w-3xl space-y-6">
      {/* Section 1 — header */}
      <div className="bg-white rounded-lg border border-gray-200 p-4">
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-semibold text-gray-900">{account.mfd_name}</h1>
            <p className="text-sm text-gray-500">RM: {account.rm_name}</p>
          </div>
          <div className="flex gap-2">
            <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-gray-100 text-gray-800 capitalize">
              {account.subscription_tier} · {account.subscription_status}
            </span>
            <span
              className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                HEALTH_STYLES[account.health_status] || "bg-gray-100 text-gray-800"
              }`}
            >
              Score: {account.engagement_score}
            </span>
          </div>
        </div>
      </div>

      {/* Section 2 — usage summary */}
      <SectionCard title="Usage summary">
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 text-sm">
          <div>
            <p className="text-gray-500">Logins (7d / 14d / 28d)</p>
            <p className="text-gray-900 font-medium">
              {usage.login_count_7d ?? "—"} / {usage.login_count_14d ?? "—"} / {usage.login_count_28d ?? "—"}
            </p>
          </div>
          <div>
            <p className="text-gray-500">Transactions (7d)</p>
            <p className="text-gray-900 font-medium">{usage.transaction_count_7d ?? "—"}</p>
          </div>
          <div>
            <p className="text-gray-500">Transaction value (7d)</p>
            <p className="text-gray-900 font-medium">
              {usage.transaction_value_7d != null ? `₹${usage.transaction_value_7d.toLocaleString("en-IN")}` : "—"}
            </p>
          </div>
          <div>
            <p className="text-gray-500">AI assistant uses (7d)</p>
            <p className="text-gray-900 font-medium">{usage.ai_usage_count_7d ?? "—"}</p>
          </div>
          <div>
            <p className="text-gray-500">NFT feature uses (7d)</p>
            <p className="text-gray-900 font-medium">{usage.nft_usage_count_7d ?? "—"}</p>
          </div>
        </div>

        <div className="mt-4">
          <p className="text-gray-500 text-sm mb-1">Top AI search queries</p>
          <div className="flex flex-wrap gap-2">
            {(usage.top_ai_search_queries || []).length === 0 && (
              <p className="text-sm text-gray-400">No queries recorded</p>
            )}
            {(usage.top_ai_search_queries || []).map((q, i) => (
              <span key={i} className="bg-gray-100 text-gray-700 text-xs rounded-full px-3 py-1">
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
        {alerts === null && <p className="text-sm text-gray-500">Loading...</p>}
        {alerts && alerts.length === 0 && (
          <p className="text-sm text-gray-500">No alerts for this MFD yet.</p>
        )}
        {alerts && alerts.length > 0 && (
          <div className="divide-y divide-gray-100">
            {alerts.map((alert) => {
              const metrics = formatTriggerMetrics(alert.trigger_metrics);
              return (
                <div key={alert.id} className="py-2 flex items-center justify-between text-sm gap-3">
                  <div className="min-w-0">
                    <p className="text-gray-900 font-medium">
                      {ALERT_TYPE_LABELS[alert.type] || alert.type}
                    </p>
                    <p className="text-gray-500 text-xs">
                      {new Date(alert.created_at).toLocaleDateString()}
                    </p>
                    {metrics.length > 0 && (
                      <p className="text-xs text-gray-400 mt-0.5">
                        {metrics.map((m) => `${m.label}: ${m.value}`).join(" · ")}
                      </p>
                    )}
                  </div>
                  <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-gray-100 text-gray-700 capitalize shrink-0">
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
        <p className="text-sm text-gray-700">{account.next_action}</p>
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
  );
}
