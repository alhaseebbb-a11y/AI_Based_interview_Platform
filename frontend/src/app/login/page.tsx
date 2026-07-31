"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { loginApi, registerApi, UserRole, getAuthUser } from "@/lib/api/auth";


export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [role, setRole] = useState<UserRole>("RECRUITER");

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  // If user is already logged in, redirect them immediately
  useEffect(() => {
    const existing = getAuthUser();
    if (existing) {
      router.replace(existing.role === "RECRUITER" ? "/recruiter" : "/interview/demo");
    }
  }, [router]);


  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      if (mode === "login") {
        const auth = await loginApi(email, password);
        if (auth.user.role === "RECRUITER") {
          router.push("/recruiter");
        } else {
          router.push("/candidate/dashboard");
        }
      } else {
        if (!name.trim()) {
          throw new Error("Full name is required for registration.");
        }
        const auth = await registerApi(name, email, password, role);
        if (auth.user.role === "RECRUITER") {
          router.push("/recruiter");
        } else {
          router.push("/candidate/dashboard");
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication error.");
    } finally {
      setLoading(false);
    }
  };

  const fillDemoRecruiter = () => {
    setEmail("recruiter@platform.com");
    setPassword("password123");
    setRole("RECRUITER");
    setMode("login");
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-950 px-4 py-12 text-slate-100">
      <div className="w-full max-w-md rounded-3xl border border-white/10 bg-slate-900/80 p-8 shadow-2xl backdrop-blur-xl">
        {/* Header */}
        <div className="text-center">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl border border-purple-500/30 bg-purple-950/40 text-purple-400 shadow-[0_0_30px_rgba(168,85,247,0.3)]">
            🔑
          </div>
          <h2 className="mt-4 text-2xl font-extrabold text-white">
            {mode === "login" ? "Welcome Back" : "Create Account"}
          </h2>
          <p className="mt-1 text-xs text-slate-400">
            Sign in to access your Recruiter Dashboard or Candidate Portal
          </p>
        </div>

        {/* Role Selector Tabs */}
        <div className="mt-6 flex rounded-xl border border-white/10 bg-slate-950/60 p-1">
          <button
            type="button"
            onClick={() => setRole("RECRUITER")}
            className={`flex-1 rounded-lg py-2 text-xs font-bold transition ${
              role === "RECRUITER"
                ? "bg-purple-600 text-white shadow-md"
                : "text-slate-400 hover:text-white"
            }`}
          >
            🏢 Recruiter
          </button>
          <button
            type="button"
            onClick={() => setRole("CANDIDATE")}
            className={`flex-1 rounded-lg py-2 text-xs font-bold transition ${
              role === "CANDIDATE"
                ? "bg-purple-600 text-white shadow-md"
                : "text-slate-400 hover:text-white"
            }`}
          >
            👤 Candidate
          </button>
        </div>

        {/* Error Notification */}
        {error && (
          <div className="mt-4 rounded-xl border border-rose-500/30 bg-rose-950/40 p-3 text-xs text-rose-300">
            {error}
          </div>
        )}

        {/* Form */}
        <form onSubmit={handleSubmit} className="mt-6 flex flex-col gap-4">
          {mode === "register" && (
            <div className="flex flex-col gap-1.5">
              <label className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                Full Name
              </label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Jane Doe"
                className="rounded-xl border border-white/10 bg-slate-950/80 px-4 py-3 text-sm text-white placeholder-slate-500 outline-none transition focus:border-purple-500"
                required
              />
            </div>
          )}

          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-300">
              Email Address
            </label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@company.com"
              className="rounded-xl border border-white/10 bg-slate-950/80 px-4 py-3 text-sm text-white placeholder-slate-500 outline-none transition focus:border-purple-500"
              required
            />
          </div>

          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-300">
              Password
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="rounded-xl border border-white/10 bg-slate-950/80 px-4 py-3 text-sm text-white placeholder-slate-500 outline-none transition focus:border-purple-500"
              required
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="mt-2 w-full rounded-2xl bg-gradient-to-r from-purple-600 to-indigo-600 py-3.5 text-sm font-bold text-white shadow-[0_0_25px_rgba(147,51,234,0.4)] transition hover:scale-[1.01] active:scale-[0.99] disabled:opacity-50"
          >
            {loading
              ? "Authenticating..."
              : mode === "login"
              ? `Log In as ${role.toLowerCase()} →`
              : `Register as ${role.toLowerCase()} →`}
          </button>
        </form>

        {/* Quick Demo Recruiter Auto-Fill */}
        {mode === "login" && role === "RECRUITER" && (
          <div className="mt-6 border-t border-white/10 pt-4 text-center">
            <button
              type="button"
              onClick={fillDemoRecruiter}
              className="text-xs font-semibold text-purple-400 hover:text-purple-300 underline underline-offset-4 transition"
            >
              ⚡ Auto-fill Seeded Recruiter Credentials (recruiter@platform.com)
            </button>
          </div>
        )}

        {/* Mode Toggle Footer */}
        <div className="mt-4 text-center text-xs text-slate-400">
          {mode === "login" ? (
            <span>
              Don&apos;t have an account?{" "}
              <button
                type="button"
                onClick={() => setMode("register")}
                className="font-bold text-purple-400 hover:underline"
              >
                Sign up
              </button>
            </span>
          ) : (
            <span>
              Already have an account?{" "}
              <button
                type="button"
                onClick={() => setMode("login")}
                className="font-bold text-purple-400 hover:underline"
              >
                Log in
              </button>
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
