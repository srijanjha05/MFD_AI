"use client";

import { useEffect, useState } from "react";
import {
  getLatestPlatformDigest,
  generatePlatformDigest,
  getPlatformDigestHistory,
} from "@/lib/api";
import Button from "@/components/ui/Button";

function QueryChips({ queries }) {
  if (!queries || queries.length === 0) {
    return <p className="text-sm text-ce-subtle">No queries recorded this week.</p>;
  }
  return (
    <div className="flex flex-wrap gap-2">
      {queries.map((q) => (
        <span
          key={q}
          className="inline-block rounded-full bg-ce-teal/10 text-ce-teal text-xs font-medium px-2.5 py-1"
        >
          {q}
        </span>
      ))}
    </div>
  );
}

function GenerateButton({ rmId, onGenerated }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function handleClick() {
    setBusy(true);
    setError("");
    try {
      const digest = await generatePlatformDigest(rmId);
      onGenerated(digest);
    } catch {
      setError("Failed to generate digest — please try again");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-2">
      <Button variant="primary" size="sm" onClick={handleClick} disabled={busy} loading={busy}>
        {busy ? "Generating..." : "Generate this week's digest"}
      </Button>
      {error && <p className="text-xs text-red-400">{error}</p>}
    </div>
  );
}

export default function IntelligenceDigestWidget({ rmId, mode = "widget" }) {
  const [digest, setDigest] = useState(null);
  const [history, setHistory] = useState(null);
  const [loaded, setLoaded] = useState(false);
  const [expanded, setExpanded] = useState(mode === "full");
  const [error, setError] = useState("");

  function load() {
    if (!rmId) return;
    getLatestPlatformDigest(rmId)
      .then((data) => setDigest(data?.digest === null ? null : data))
      .catch(() => setError("Failed to load weekly intelligence digest"))
      .finally(() => setLoaded(true));
  }

  useEffect(() => {
    if (mode === "widget" && !expanded) return;
    load();
  }, [rmId, mode, expanded]);

  useEffect(() => {
    if (mode !== "full" || !digest || !rmId) return;
    getPlatformDigestHistory(rmId, 4)
      .then((rows) => setHistory(rows.filter((r) => r.id !== digest.id).slice(0, 3)))
      .catch(() => setHistory([]));
  }, [mode, digest, rmId]);

  if (mode === "widget" && !expanded) {
    return (
      <button
        type="button"
        onClick={() => setExpanded(true)}
        className="w-full text-left bg-ce-card border border-ce-border rounded-xl px-4 py-3 text-sm font-medium text-ce-muted hover:border-ce-teal/30 hover:text-white transition-all"
      >
        📊 This Week&apos;s Intelligence — click to expand
      </button>
    );
  }

  if (!loaded) {
    return <p className="text-sm text-ce-subtle">Loading weekly intelligence...</p>;
  }

  if (error) {
    return <p className="text-sm text-red-400">{error}</p>;
  }

  if (!digest) {
    return (
      <div className="bg-ce-card border border-ce-border rounded-xl p-4 space-y-3">
        <p className="text-sm text-ce-subtle">No digest yet for this week.</p>
        <GenerateButton rmId={rmId} onGenerated={setDigest} />
      </div>
    );
  }

  const shifts = digest.adoption_shifts || {};

  return (
    <div className="bg-ce-card border border-ce-border rounded-xl p-4 space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-white">
          📊 Weekly Intelligence — {digest.week_start} to {digest.week_end}
        </h3>
        {mode === "widget" && (
          <button type="button" onClick={() => setExpanded(false)} className="text-xs text-ce-subtle hover:text-white">
            Collapse
          </button>
        )}
      </div>

      <p className="text-sm text-ce-muted whitespace-pre-wrap leading-relaxed">{digest.ai_summary}</p>

      <div className="space-y-2">
        <p className="text-xs font-medium text-ce-subtle uppercase tracking-wide">Top Search Queries</p>
        {mode === "full" && digest.raw_data && Object.keys(digest.raw_data).length > 0 ? (
          <ol className="text-sm text-ce-muted space-y-1">
            {Object.entries(digest.raw_data)
              .sort((a, b) => b[1] - a[1])
              .map(([term, count]) => (
                <li key={term} className="flex items-center justify-between">
                  <span>{term}</span>
                  <span className="text-xs text-ce-subtle">{count}×</span>
                </li>
              ))}
          </ol>
        ) : (
          <QueryChips queries={digest.top_queries} />
        )}
      </div>

      <div>
        <p className="text-xs font-medium text-ce-subtle uppercase tracking-wide mb-1">Adoption Shifts</p>
        {mode === "full" ? (
          <div className="grid grid-cols-2 gap-4">
            <div>
              <p className="text-xs font-semibold text-ce-muted mb-1">Newly adopted AI Assistant</p>
              {shifts.newly_adopted_ai?.length ? (
                <ul className="text-sm text-ce-muted list-disc list-inside">
                  {shifts.newly_adopted_ai.map((name) => <li key={name}>{name}</li>)}
                </ul>
              ) : (
                <p className="text-sm text-ce-subtle">None this week</p>
              )}
            </div>
            <div>
              <p className="text-xs font-semibold text-ce-muted mb-1">Newly adopted NFT Feature</p>
              {shifts.newly_adopted_nft?.length ? (
                <ul className="text-sm text-ce-muted list-disc list-inside">
                  {shifts.newly_adopted_nft.map((name) => <li key={name}>{name}</li>)}
                </ul>
              ) : (
                <p className="text-sm text-ce-subtle">None this week</p>
              )}
            </div>
          </div>
        ) : (
          <p className="text-sm text-ce-muted">{shifts.description}</p>
        )}
      </div>

      {mode === "widget" && (
        <a href="/calendar" className="inline-block text-xs text-ce-teal hover:underline">
          View on Calendar →
        </a>
      )}

      {mode === "full" && (
        <div className="border-t border-ce-border pt-3">
          {history === null ? (
            <p className="text-xs text-ce-subtle">Loading previous weeks...</p>
          ) : history.length === 0 ? (
            <p className="text-xs text-ce-subtle">No previous weeks yet.</p>
          ) : (
            <details>
              <summary className="text-xs font-medium text-ce-teal cursor-pointer hover:underline">
                View Full History ({history.length})
              </summary>
              <div className="mt-2 space-y-2">
                {history.map((h) => (
                  <div key={h.id} className="bg-ce-elevated rounded-md px-3 py-2">
                    <p className="text-xs font-medium text-ce-muted">
                      {h.week_start} to {h.week_end} — {h.query_count} queries
                    </p>
                    <p className="text-xs text-ce-subtle mt-1">{h.ai_summary}</p>
                  </div>
                ))}
              </div>
            </details>
          )}
        </div>
      )}
    </div>
  );
}
