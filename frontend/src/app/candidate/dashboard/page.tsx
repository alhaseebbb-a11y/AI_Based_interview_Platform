"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { getAuthUser, logout } from "@/lib/api/auth";
import { listCandidateMockInterviews, MockInterview } from "@/lib/api/client";

export default function CandidateDashboardPage() {
  const router = useRouter();
  const [currentUser, setCurrentUser] = useState<{ name: string; email: string } | null>(null);
  const [interviews, setInterviews] = useState<MockInterview[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const user = getAuthUser();
    if (!user) {
      router.push("/login");
      return;
    }
    setCurrentUser(user);

    async function loadInterviews() {
      try {
        const data = await listCandidateMockInterviews();
        setInterviews(data);
      } catch (err) {
        console.error("Failed to load candidate mock interviews:", err);
      } finally {
        setLoading(false);
      }
    }

    loadInterviews();
  }, [router]);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {/* Top Header Navigation */}
      <header className="border-b border-white/10 bg-slate-900/60 backdrop-blur-xl sticky top-0 z-50">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-tr from-purple-600 to-indigo-600 font-bold text-white shadow-lg">
              🎯
            </div>
            <div>
              <h1 className="text-lg font-bold text-white">AI Candidate Platform</h1>
              <p className="text-xs text-purple-400 font-medium">Candidate Mock Interview Module</p>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <div className="text-right text-xs">
              <p className="font-semibold text-white">{currentUser?.name || "Candidate User"}</p>
              <p className="text-slate-400">{currentUser?.email || "candidate@platform.com"}</p>
            </div>
            <button
              onClick={() => {
                logout();
                router.push("/login");
              }}
              className="rounded-xl border border-white/10 bg-slate-900 px-3 py-1.5 text-xs font-semibold text-slate-300 transition hover:bg-rose-500/20 hover:text-rose-400 hover:border-rose-500/30"
            >
              Log Out
            </button>
          </div>
        </div>
      </header>

      {/* Main Dashboard Workspace */}
      <main className="mx-auto max-w-7xl px-6 py-10 flex flex-col gap-8">
        {/* Welcome & Action Card */}
        <div className="relative overflow-hidden rounded-3xl border border-purple-500/30 bg-gradient-to-r from-slate-900 via-purple-950/40 to-slate-900 p-8 shadow-2xl backdrop-blur-xl">
          <div className="relative z-10 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
            <div className="max-w-2xl flex flex-col gap-2">
              <span className="inline-flex items-center gap-2 rounded-full border border-purple-500/30 bg-purple-500/10 px-3 py-1 text-xs font-semibold text-purple-300">
                ✨ Candidate Practice Center
              </span>
              <h2 className="text-3xl font-extrabold text-white">
                Welcome, {currentUser?.name || "Candidate"}!
              </h2>
              <p className="text-sm text-slate-300">
                Practice technical interviews tailored to your target job role and resume skills using real local AI. Receive immediate scores out of 10, independent expected answers, and detailed overall performance analysis.
              </p>
            </div>

            <Link
              href="/candidate/mock-interview/new"
              className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-purple-600 to-indigo-600 px-6 py-3.5 text-sm font-bold text-white shadow-[0_0_25px_rgba(147,51,234,0.4)] transition hover:scale-[1.02] hover:shadow-[0_0_35px_rgba(147,51,234,0.6)] active:scale-[0.98]"
            >
              <span>⚡ Start New Mock Interview</span>
            </Link>
          </div>
        </div>

        {/* Previous Mock Interviews Table */}
        <div className="flex flex-col gap-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xl font-bold text-white flex items-center gap-2">
              <span>📋</span> Previous Mock Interviews
            </h3>
            <span className="text-xs text-slate-400">
              Total Sessions: {interviews.length}
            </span>
          </div>

          {loading ? (
            <div className="rounded-2xl border border-white/10 bg-slate-900/60 p-12 text-center text-slate-400">
              Loading your practice sessions...
            </div>
          ) : interviews.length === 0 ? (
            <div className="rounded-3xl border border-white/10 bg-slate-900/40 p-12 text-center flex flex-col items-center gap-4">
              <div className="h-16 w-16 rounded-2xl bg-purple-500/10 border border-purple-500/20 flex items-center justify-center text-2xl">
                🎓
              </div>
              <div className="max-w-md">
                <h4 className="text-lg font-bold text-white">No Mock Interviews Yet</h4>
                <p className="mt-1 text-xs text-slate-400">
                  You haven't completed any mock interviews yet. Start your first session to evaluate your skills with real AI!
                </p>
              </div>
              <Link
                href="/candidate/mock-interview/new"
                className="mt-2 rounded-xl bg-purple-600 px-5 py-2.5 text-xs font-semibold text-white hover:bg-purple-500"
              >
                Start First Mock Interview →
              </Link>
            </div>
          ) : (
            <div className="overflow-hidden rounded-2xl border border-white/10 bg-slate-900/60 shadow-xl backdrop-blur-xl">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="border-b border-white/10 bg-slate-950/60 uppercase tracking-wider text-slate-400 font-semibold">
                  <tr>
                    <th className="px-6 py-4">Job Role</th>
                    <th className="px-6 py-4">Questions</th>
                    <th className="px-6 py-4">Date</th>
                    <th className="px-6 py-4">Status</th>
                    <th className="px-6 py-4">Final Score</th>
                    <th className="px-6 py-4 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {interviews.map((item) => (
                    <tr key={item.id} className="transition hover:bg-white/5">
                      <td className="px-6 py-4 font-bold text-white flex items-center gap-2">
                        <span>💼</span> {item.job_role}
                      </td>
                      <td className="px-6 py-4 text-slate-300 font-medium">
                        {item.question_count} Questions
                      </td>
                      <td className="px-6 py-4 text-slate-400">
                        {new Date(item.created_at).toLocaleDateString(undefined, {
                          month: "short",
                          day: "numeric",
                          year: "numeric",
                        })}
                      </td>
                      <td className="px-6 py-4">
                        <span
                          className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[10px] font-semibold border ${
                            item.status === "COMPLETED"
                              ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-400"
                              : "bg-amber-500/10 border-amber-500/30 text-amber-400"
                          }`}
                        >
                          {item.status === "COMPLETED" ? "✓ Completed" : "⏳ In Progress"}
                        </span>
                      </td>
                      <td className="px-6 py-4 font-extrabold text-purple-400 text-sm">
                        {item.final_score !== null && item.final_score !== undefined
                          ? `${item.final_score} / 10`
                          : "Pending"}
                      </td>
                      <td className="px-6 py-4 text-right">
                        <Link
                          href={
                            item.status === "COMPLETED"
                              ? `/candidate/mock-interview/${item.id}/results`
                              : `/candidate/mock-interview/${item.id}`
                          }
                          className="rounded-lg bg-purple-600/20 border border-purple-500/30 px-3 py-1.5 text-xs font-semibold text-purple-300 transition hover:bg-purple-600 hover:text-white"
                        >
                          {item.status === "COMPLETED" ? "View Results →" : "Continue →"}
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
