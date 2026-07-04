"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  getResponsivenessStats,
  getHealthMap,
  getLatestDigest,
  getConversionStats,
  getRecentConversions,
} from "@/lib/api";

const DOT_STYLES = {
  green: "bg-green-500",
  amber: "bg-amber-500",
  red: "bg-red-500",
};

const RESPONSE_BADGE = (pct) => {
  if (pct >= 80) return { label: "On track", className: "bg-green-100 text-green-800" };
  if (pct >= 60) return { label: "Needs attention", className: "bg-amber-100 text-amber-800" };
  return { label: "Low responsiveness", className: "bg-red-100 text-red-800" };
};

const PLATFORM_LABELS = {
  linkedin: "LinkedIn",
  instagram: "Instagram",
  twitter: "Twitter/X",
  youtube: "YouTube",
};

function formatTime(minutes) {
  if (minutes === null || minutes === undefined) return "No data yet";
  if (minutes >= 60) return `${(minutes / 60).toFixed(1)} hrs`;
  return `${minutes.toFixed(0)} min`;
}

function weekOfLabel() {
  const now = new Date();
  const monday = new Date(now);
  const day = monday.getDay();
  const diff = (day === 0 ? -6 : 1) - day;
  monday.setDate(monday.getDate() + diff);
  return monday.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
}

export default function TeamPage() {
  const [rmStats, setRmStats] = useState(null);
  const [accounts, setAccounts] = useState(null);
  const [digest, setDigest] = useState(null);
  const [conversionStats, setConversionStats] = useState(null);
  const [recentConversions, setRecentConversions] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      getResponsivenessStats(),
      getHealthMap(),
      getLatestDigest(),
      getConversionStats(),
      getRecentConversions(),
    ])
      .then(([rm, acc, dig, conv, recent]) => {
        setRmStats(rm);
        setAccounts(acc);
        setDigest(dig);
        setConversionStats(conv);
        setRecentConversions(recent);
      })
      .catch(() => setError("Failed to load team dashboard"));
  }, []);

  if (error) {
    return <p className="text-sm text-red-600">{error}</p>;
  }

  if (!rmStats || !accounts || !conversionStats || !recentConversions) {
    return <p className="text-sm text-gray-500">Loading team dashboard...</p>;
  }

  const teams = [...new Set(rmStats.map((r) => r.team).filter(Boolean))];
  const teamLabel = teams.length === 1 ? teams[0] : teams.length > 1 ? teams.join(", ") : "All Teams";

  const accountsByRm = accounts.reduce((acc, a) => {
    (acc[a.rm_id] = acc[a.rm_id] || []).push(a);
    return acc;
  }, {});

  const sortedRmStats = [...rmStats].sort(
    (a, b) => (a.response_rate_pct ?? 0) - (b.response_rate_pct ?? 0)
  );

  const topDevelopments = digest?.content?.top_developments?.slice(0, 5) || [];

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-gray-900">Team Health Overview</h1>
        <p className="text-sm text-gray-500">
          {teamLabel} — {rmStats.length} RMs — {accounts.length} total MFD accounts — Week of {weekOfLabel()}
        </p>
      </div>

      <div>
        <h2 className="text-lg font-semibold text-gray-900 mb-3">RM Performance</h2>
        {sortedRmStats.length === 0 ? (
          <p className="text-sm text-gray-500">No RM responsiveness data yet.</p>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {sortedRmStats.map((rm) => {
              const badge = RESPONSE_BADGE(rm.response_rate_pct ?? 0);
              const book = accountsByRm[rm.rm_id] || [];
              return (
                <div key={rm.rm_id} className="rounded-lg border border-gray-200 bg-white p-4 space-y-3">
                  <div>
                    <p className="font-semibold text-gray-900">{rm.rm_name || rm.rm_id}</p>
                    <p className="text-xs text-gray-500">{rm.territory || "No territory set"}</p>
                  </div>

                  <div className="flex flex-wrap gap-1">
                    {book.length === 0 ? (
                      <span className="text-xs text-gray-400">No MFD accounts</span>
                    ) : (
                      book.map((acc) => (
                        <span
                          key={acc.id}
                          title={`${acc.mfd_name} — ${acc.engagement_score}`}
                          className={`inline-block w-2.5 h-2.5 rounded-full ${
                            DOT_STYLES[acc.health_status] || "bg-gray-300"
                          }`}
                        />
                      ))
                    )}
                  </div>

                  <div className="flex items-center justify-between">
                    <span className={`text-xs font-medium px-2 py-1 rounded-full ${badge.className}`}>
                      {badge.label} ({(rm.response_rate_pct ?? 0).toFixed(0)}%)
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-2 text-xs text-gray-600">
                    <p>Received: {rm.total_alerts_received}</p>
                    <p>Actioned: {rm.total_alerts_actioned}</p>
                    <p>Rejected: {rm.total_alerts_rejected}</p>
                    <p>Pending: {rm.total_alerts_pending}</p>
                  </div>

                  <p className="text-xs text-gray-600">
                    Avg time to action: {formatTime(rm.avg_time_to_action_minutes)}
                  </p>
                </div>
              );
            })}
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-lg border border-gray-200 bg-white p-4">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-lg font-semibold text-gray-900">This Week's Competitor Developments</h2>
            <Link href="/competitors" className="text-xs text-blue-600 hover:underline">
              Full Competitor Watch →
            </Link>
          </div>
          {topDevelopments.length === 0 ? (
            <p className="text-sm text-gray-500">{digest?.message || "No competitor digest yet."}</p>
          ) : (
            <ul className="space-y-3">
              {topDevelopments.map((d, i) => (
                <li key={i} className="border-b border-gray-100 pb-2 last:border-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-[10px] uppercase font-semibold px-2 py-0.5 rounded bg-gray-100 text-gray-700">
                      {d.development_type}
                    </span>
                    <span className="text-sm font-medium text-gray-900">{d.competitor_name}</span>
                    <span className="text-xs text-gray-400 ml-auto">score {d.relevance_score}</span>
                  </div>
                  <p className="text-sm text-gray-600">{d.ai_summary || d.summary}</p>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="rounded-lg border border-gray-200 bg-white p-4">
          <h2 className="text-lg font-semibold text-gray-900 mb-3">Follow-Prompt Conversion</h2>

          <div className="flex items-end gap-3 mb-4">
            <p className="text-3xl font-bold text-gray-900">
              {conversionStats.conversion_rate_pct.toFixed(0)}%
            </p>
            <p className="text-sm text-gray-500 pb-1">
              {conversionStats.total_converted} of {conversionStats.total_prompts_sent} converted
            </p>
          </div>

          <table className="w-full text-sm mb-4">
            <thead>
              <tr className="text-left text-xs text-gray-500">
                <th className="pb-1">Platform</th>
                <th className="pb-1">Sent</th>
                <th className="pb-1">Converted</th>
                <th className="pb-1">Rate</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(conversionStats.by_platform).map(([platform, stat]) => (
                <tr key={platform} className="border-t border-gray-100">
                  <td className="py-1">{PLATFORM_LABELS[platform] || platform}</td>
                  <td className="py-1">{stat.sent}</td>
                  <td className="py-1">{stat.converted}</td>
                  <td className="py-1">{stat.rate_pct.toFixed(0)}%</td>
                </tr>
              ))}
            </tbody>
          </table>

          <p className="text-xs font-semibold text-gray-500 mb-2">Recent Conversions</p>
          {recentConversions.length === 0 ? (
            <p className="text-sm text-gray-500">No conversions yet.</p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {recentConversions.slice(0, 3).map((c) => (
                <span
                  key={c.id}
                  className="text-xs bg-blue-50 text-blue-700 px-2 py-1 rounded-full"
                >
                  {c.mfd_name} · {PLATFORM_LABELS[c.platform] || c.platform}
                </span>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
