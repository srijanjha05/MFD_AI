"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getHealthMap } from "@/lib/api";

const TILE_STYLES = {
  green: "bg-green-100 hover:bg-green-200 text-green-900",
  amber: "bg-amber-100 hover:bg-amber-200 text-amber-900",
  red: "bg-red-100 hover:bg-red-200 text-red-900",
};

export default function HealthMapPage() {
  const router = useRouter();
  const [accounts, setAccounts] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getHealthMap()
      .then(setAccounts)
      .catch(() => setError("Failed to load health map"));
  }, []);

  if (error) {
    return <p className="text-sm text-red-600">{error}</p>;
  }

  if (accounts === null) {
    return <p className="text-sm text-gray-500">Loading health map...</p>;
  }

  const counts = accounts.reduce(
    (acc, a) => {
      acc[a.health_status] = (acc[a.health_status] || 0) + 1;
      return acc;
    },
    { green: 0, amber: 0, red: 0 }
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-gray-900">MFD Health Map</h1>
        <p className="text-sm text-gray-500">
          {counts.green} healthy · {counts.amber} at risk · {counts.red} critical
        </p>
      </div>

      {accounts.length === 0 ? (
        <p className="text-sm text-gray-500">No MFD accounts found.</p>
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-6 lg:grid-cols-10 gap-3">
          {accounts.map((account) => (
            <button
              key={account.id}
              type="button"
              onClick={() => router.push(`/clients/${account.id}`)}
              className={`rounded-lg p-3 text-left transition-all hover:-translate-y-0.5 hover:shadow-md ${
                TILE_STYLES[account.health_status] || "bg-gray-100 text-gray-900"
              }`}
            >
              <p className="text-xs font-semibold truncate">{account.mfd_name}</p>
              <p className="text-xs opacity-75 mt-1">{account.engagement_score}</p>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
