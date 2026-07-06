"use client";

import Link from "next/link";
import { useRouter, usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import {
  LayoutDashboard,
  Grid2x2,
  CalendarDays,
  BarChart3,
  MessageSquare,
  Settings,
  ChevronLeft,
  ChevronRight,
  LogOut,
} from "lucide-react";

const NAV_LINKS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/clients/health-map", label: "Health Map", icon: Grid2x2 },
  { href: "/calendar", label: "Calendar", icon: CalendarDays },
  { href: "/competitive-intelligence", label: "Intelligence", icon: BarChart3 },
  { href: "/daily-mentions", label: "Daily Mentions", icon: MessageSquare },
  { href: "/settings", label: "Settings", icon: Settings },
];

export default function Sidebar() {
  const pathname = usePathname();
  const router = useRouter();
  const [mfdName, setMfdName] = useState("");
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    setMfdName(localStorage.getItem("mfd_name") || "");
    const stored = localStorage.getItem("sidebar-collapsed");
    if (stored) setCollapsed(JSON.parse(stored));
  }, []);

  function toggleCollapse() {
    const next = !collapsed;
    setCollapsed(next);
    localStorage.setItem("sidebar-collapsed", JSON.stringify(next));
  }

  function handleLogout() {
    localStorage.removeItem("mfd_token");
    localStorage.removeItem("mfd_id");
    localStorage.removeItem("mfd_name");
    router.replace("/login");
  }

  return (
    <aside
      className={`
        flex flex-col bg-ce-card border-r border-ce-border
        transition-all duration-300 ease-in-out flex-shrink-0
        ${collapsed ? "w-16" : "w-60"}
      `}
      style={{ minHeight: "100vh" }}
    >
      {/* Logo */}
      <div className="flex items-center justify-between p-4 border-b border-ce-border">
        {!collapsed && (
          <div className="min-w-0">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/logo-full.png" alt="Compass" className="h-7 w-auto max-w-[168px] object-contain object-left" />
          </div>
        )}
        {collapsed && (
          // eslint-disable-next-line @next/next/no-img-element
          <img src="/logo-icon.png" alt="Compass" className="w-8 h-8 object-contain mx-auto" />
        )}
        {!collapsed && (
          <button onClick={toggleCollapse} className="text-ce-subtle hover:text-white p-1 rounded flex-shrink-0">
            <ChevronLeft size={16} />
          </button>
        )}
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-2 space-y-1 overflow-y-auto">
        {NAV_LINKS.map(({ href, label, icon: Icon }) => {
          const active = pathname === href || pathname?.startsWith(href + "/");
          return (
            <Link
              key={href}
              href={href}
              title={collapsed ? label : undefined}
              className={`
                flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium
                transition-all duration-150 group relative
                ${active
                  ? "bg-ce-teal/10 text-ce-teal border-l-2 border-ce-teal"
                  : "text-ce-muted hover:text-white hover:bg-white/5 border-l-2 border-transparent"}
                ${collapsed ? "justify-center" : ""}
              `}
            >
              <Icon size={18} className="flex-shrink-0" />
              {!collapsed && <span>{label}</span>}
              {collapsed && (
                <div className="absolute left-full ml-2 px-2 py-1 bg-ce-elevated border border-ce-border rounded text-white text-xs whitespace-nowrap opacity-0 group-hover:opacity-100 pointer-events-none z-50 transition-opacity">
                  {label}
                </div>
              )}
            </Link>
          );
        })}
      </nav>

      {/* Collapse toggle (when collapsed) */}
      {collapsed && (
        <div className="p-2 border-t border-ce-border">
          <button
            onClick={toggleCollapse}
            className="w-full flex justify-center p-2 text-ce-subtle hover:text-white rounded-lg hover:bg-white/5"
          >
            <ChevronRight size={16} />
          </button>
        </div>
      )}

      {/* User card + logout */}
      <div className="p-3 border-t border-ce-border">
        {!collapsed ? (
          <div className="flex items-center gap-3 p-2 rounded-lg hover:bg-white/5 group">
            <div className="w-8 h-8 bg-ce-teal rounded-full flex items-center justify-center flex-shrink-0 text-white text-xs font-bold">
              {mfdName ? mfdName.slice(0, 2).toUpperCase() : "RM"}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-white text-xs font-medium truncate">{mfdName || "Relationship Manager"}</p>
              <p className="text-ce-subtle text-xs truncate">Compoundexpress</p>
            </div>
            <button
              onClick={handleLogout}
              title="Logout"
              className="text-ce-subtle hover:text-red-400 opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0"
            >
              <LogOut size={14} />
            </button>
          </div>
        ) : (
          <button
            onClick={handleLogout}
            title="Logout"
            className="w-full flex justify-center p-2 text-ce-subtle hover:text-red-400 rounded-lg hover:bg-white/5"
          >
            <LogOut size={16} />
          </button>
        )}
      </div>
    </aside>
  );
}
