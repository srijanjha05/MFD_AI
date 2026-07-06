"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { login } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      const data = await login(username, password);
      localStorage.setItem("mfd_token", data.token);
      localStorage.setItem("mfd_id", data.mfd_id);
      localStorage.setItem("mfd_name", data.mfd_name);
      router.replace("/dashboard");
    } catch (err) {
      setError("Invalid credentials");
    } finally {
      setLoading(false);
    }
  }

  const inputClass =
    "w-full bg-ce-elevated border border-ce-border rounded-lg px-4 py-3 text-white placeholder-ce-subtle focus:outline-none focus:border-ce-teal focus:ring-1 focus:ring-ce-teal text-sm";

  return (
    <div className="min-h-screen bg-ce-navy flex">
      {/* Left panel */}
      <div className="hidden lg:flex flex-col justify-center px-16 w-2/5 bg-ce-card border-r border-ce-border relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-br from-ce-teal/5 to-transparent pointer-events-none" />
        <div className="absolute -bottom-32 -left-32 w-96 h-96 bg-ce-teal/5 rounded-full blur-3xl pointer-events-none" />

        <div className="relative z-10">
          <div className="mb-12">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/logo-full.png" alt="Compass" className="h-10 w-auto max-w-[220px] object-contain object-left" />
          </div>

          <h1 className="text-3xl font-bold text-white mb-3">Internal RM Platform</h1>
          <p className="text-ce-muted text-base mb-12">AI-powered tools for relationship managers</p>

          <div className="space-y-4">
            {["Real-time MFD health monitoring", "AI-generated engagement alerts", "Competitive intelligence dashboard"].map((f) => (
              <div key={f} className="flex items-center gap-3">
                <div className="w-1.5 h-1.5 bg-ce-teal rounded-full flex-shrink-0" />
                <span className="text-ce-muted text-sm">{f}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Right panel — login form */}
      <div className="flex-1 flex items-center justify-center p-8">
        <div className="w-full max-w-md">
          <div className="bg-ce-card border border-ce-border rounded-2xl p-10 shadow-card border-t-2 border-t-ce-teal">
            <h2 className="text-2xl font-bold text-white mb-1">Welcome back</h2>
            <p className="text-ce-muted text-sm mb-8">Sign in to your workspace</p>

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-ce-muted mb-1">Username</label>
                <input
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="rajesh"
                  className={inputClass}
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-ce-muted mb-1">Password</label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="demo123"
                  className={inputClass}
                />
              </div>

              {error && <p className="text-sm text-red-400">{error}</p>}

              <button
                type="submit"
                disabled={loading}
                className="w-full bg-ce-teal hover:bg-ce-teal-dark text-white font-semibold py-3 rounded-lg transition-colors disabled:opacity-50"
              >
                {loading ? "Logging in..." : "Login"}
              </button>
            </form>

            <p className="text-xs text-ce-subtle text-center mt-4">Demo credentials: rajesh / demo123</p>
          </div>
        </div>
      </div>
    </div>
  );
}
