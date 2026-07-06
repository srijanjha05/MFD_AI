"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getHealthMap } from "@/lib/api";
import { CardSkeleton } from "@/components/ui/Skeleton";
import EmptyState from "@/components/ui/EmptyState";
import { Grid2x2 } from "lucide-react";

const DOT_STYLES = {
  green: "bg-emerald-400",
  amber: "bg-amber-400",
  red: "bg-red-400 animate-pulse-slow",
};

const TILE_STYLES = {
  green: "bg-emerald-500/10 border-emerald-500/30",
  amber: "bg-amber-500/10 border-amber-500/30",
  red: "bg-red-500/10 border-red-500/30",
};

const FILTERS = [
  { key: "all", label: "All", activeClass: "bg-ce-teal/20 border-ce-teal/50 text-ce-teal" },
  { key: "green", label: "● Healthy", activeClass: "bg-emerald-500/20 border-emerald-500/50 text-emerald-400" },
  { key: "amber", label: "● At Risk", activeClass: "bg-amber-500/20 border-amber-500/50 text-amber-400" },
  { key: "red", label: "● Critical", activeClass: "bg-red-500/20 border-red-500/50 text-red-400" },
];

export default function HealthMapPage() {
  const router = useRouter();
  const [accounts, setAccounts] = useState(null);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("all");

  useEffect(() => {
    getHealthMap()
      .then(setAccounts)
      .catch(() => setError("Failed to load health map"));
  }, []);

  if (error) {
    return (
      <div className="p-6">
        <p className="text-sm text-red-400">{error}</p>
      </div>
    );
  }

  if (accounts === null) {
    return (
      <div className="p-6 space-y-4">
        <div className="h-7 w-56 bg-ce-elevated rounded-lg animate-pulse" />
        <div className="grid grid-cols-6 gap-3">
          {Array.from({ length: 12 }).map((_, i) => <CardSkeleton key={i} />)}
        </div>
      </div>
    );
  }

  const counts = accounts.reduce(
    (acc, a) => {
      acc[a.health_status] = (acc[a.health_status] || 0) + 1;
      return acc;
    },
    { green: 0, amber: 0, red: 0 }
  );

  const filtered = filter === "all" ? accounts : accounts.filter((a) => a.health_status === filter);

  return (
    <div className="p-6 animate-fade-in">
      <div className="flex items-center justify-between mb-6 flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">MFD Health Map</h1>
          <p className="text-ce-muted text-sm mt-1">
            {counts.green} healthy · {counts.amber} at risk · {counts.red} critical
          </p>
        </div>
        <div className="flex gap-2 flex-wrap">
          {FILTERS.map((f) => (
            <button
              key={f.key}
              onClick={() => setFilter(f.key)}
              className={`px-3 py-1.5 rounded-full text-xs font-semibold border transition-all ${
                filter === f.key ? f.activeClass : "border-ce-border text-ce-muted hover:text-white"
              }`}
            >
              {f.label} {f.key === "all" ? accounts.length : counts[f.key]}
            </button>
          ))}
        </div>
      </div>

      {accounts.length === 0 ? (
        <EmptyState icon={Grid2x2} title="No MFD accounts found" />
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-6 lg:grid-cols-10 gap-3">
          {filtered.map((account) => (
            <button
              key={account.id}
              type="button"
              onClick={() => router.push(`/clients/${account.id}`)}
              className={`rounded-xl border p-3 text-left transition-all hover:-translate-y-1 hover:shadow-card-hover ${
                TILE_STYLES[account.health_status] || "bg-ce-elevated border-ce-border"
              }`}
            >
              <div className={`w-2 h-2 rounded-full mb-2 ${DOT_STYLES[account.health_status] || "bg-slate-400"}`} />
              <p className="text-xs font-semibold text-white truncate">{account.mfd_name}</p>
              <p className="text-xs text-ce-muted mt-1">{account.engagement_score}</p>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
