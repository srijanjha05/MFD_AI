"use client";

import Link from "next/link";
import { useRouter, usePathname } from "next/navigation";
import { useEffect, useState } from "react";

const NAV_LINKS = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/clients/health-map", label: "Health Map" },
  { href: "/calendar", label: "Calendar" },
  { href: "/competitors", label: "🔍 Competitors" },
  { href: "/competitive-intelligence", label: "📊 Intelligence" },
  { href: "/daily-mentions", label: "📋 Daily Mentions" },
  { href: "/team", label: "👥 Team View" },
  { href: "/settings", label: "Settings" },
];

export default function Sidebar() {
  const pathname = usePathname();
  const router = useRouter();
  const [mfdName, setMfdName] = useState("");

  useEffect(() => {
    setMfdName(localStorage.getItem("mfd_name") || "");
  }, []);

  function handleLogout() {
    localStorage.removeItem("mfd_token");
    localStorage.removeItem("mfd_id");
    localStorage.removeItem("mfd_name");
    router.replace("/login");
  }

  return (
    <aside className="w-60 shrink-0 bg-white border-r border-gray-200 flex flex-col h-full">
      <div className="px-4 py-5 border-b border-gray-200">
        <p className="text-sm text-gray-500">Logged in as</p>
        <p className="font-semibold text-gray-900 truncate">{mfdName}</p>
      </div>

      <nav className="flex-1 px-2 py-4 space-y-1">
        {NAV_LINKS.map((link) => {
          const active = pathname === link.href || pathname?.startsWith(link.href + "/");
          return (
            <Link
              key={link.href}
              href={link.href}
              className={`block rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                active
                  ? "bg-blue-100 text-blue-700"
                  : "text-gray-700 hover:bg-gray-100"
              }`}
            >
              {link.label}
            </Link>
          );
        })}
      </nav>

      <div className="px-2 py-4 border-t border-gray-200">
        <button
          onClick={handleLogout}
          className="w-full rounded-md px-3 py-2 text-sm font-medium text-red-600 hover:bg-red-50 transition-colors"
        >
          Logout
        </button>
      </div>
    </aside>
  );
}
