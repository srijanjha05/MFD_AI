"use client";

import AuthGuard from "@/components/AuthGuard";
import Sidebar from "@/components/Sidebar";
import { ToastContainer } from "@/components/ui/Toast";

export default function AppLayout({ children }) {
  return (
    <AuthGuard>
      <div className="flex h-screen bg-ce-navy overflow-hidden">
        <Sidebar />
        <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
          <main className="flex-1 overflow-y-auto bg-ce-navy">{children}</main>
        </div>
        <ToastContainer />
      </div>
    </AuthGuard>
  );
}
