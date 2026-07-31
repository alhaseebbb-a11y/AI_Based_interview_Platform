import Link from "next/link";

export default function Home() {
  return (
    <main className="mx-auto flex min-h-screen max-w-6xl flex-col items-center justify-center px-6 py-16">
      <section className="glass-panel w-full max-w-3xl rounded-3xl p-10 text-center shadow-2xl backdrop-blur-xl border border-white/10">
        <span className="mb-3 inline-block rounded-full bg-purple-500/10 px-4 py-1.5 text-xs font-semibold uppercase tracking-[0.35em] text-purple-400 border border-purple-500/20">
          Spatial AI Interview Platform
        </span>
        <h1 className="mb-4 text-4xl font-extrabold text-white md:text-5xl tracking-tight">
          AI-Powered Technical Interview & Evaluation
        </h1>
        <p className="mx-auto mb-10 max-w-2xl text-base leading-7 text-slate-300">
          Automate candidate screening, AI-generated technical questions, anti-cheat WebRTC proctoring, real-time response evaluation, and recruiter 3D dashboards.
        </p>
        <div className="flex flex-col items-center justify-center gap-4 sm:flex-row">
          <Link
            href="/login"
            className="rounded-2xl bg-gradient-to-r from-purple-600 to-indigo-600 px-8 py-4 font-semibold text-white shadow-[0_0_25px_rgba(147,51,234,0.4)] transition hover:scale-[1.02] hover:shadow-[0_0_35px_rgba(147,51,234,0.6)] active:scale-[0.98]"
          >
            Sign In / Register →
          </Link>
          <Link
            href="/candidate/dashboard"
            className="rounded-2xl border border-purple-500/30 bg-purple-950/40 px-8 py-4 font-semibold text-purple-200 backdrop-blur-xl transition hover:border-purple-500/60 hover:text-white hover:scale-[1.02] active:scale-[0.98]"
          >
            Candidate Mock Practice
          </Link>
          <Link
            href="/recruiter"
            className="rounded-2xl border border-white/15 bg-slate-900/60 px-8 py-4 font-semibold text-slate-200 backdrop-blur-xl transition hover:border-purple-500/50 hover:text-white hover:scale-[1.02] active:scale-[0.98]"
          >
            Recruiter Dashboard
          </Link>
          <Link
            href="/interview/demo"
            className="rounded-2xl border border-white/10 bg-slate-950/40 px-6 py-4 font-semibold text-slate-400 backdrop-blur-xl transition hover:text-white hover:scale-[1.02] active:scale-[0.98]"
          >
            Recruiter Job Screening Demo
          </Link>
        </div>

      </section>
    </main>
  );
}
