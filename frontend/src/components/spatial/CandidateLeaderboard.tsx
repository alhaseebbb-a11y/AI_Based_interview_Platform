"use client";

import { motion } from "framer-motion";
import { CandidateResponse } from "@/lib/api/client";

interface CandidateLeaderboardProps {
  candidates: CandidateResponse[];
  onSelectCandidate: (candidate: CandidateResponse) => void;
}

export function CandidateLeaderboard({
  candidates,
  onSelectCandidate,
}: CandidateLeaderboardProps) {
  if (!candidates || candidates.length === 0) {
    return (
      <div className="rounded-3xl border border-white/10 bg-slate-900/40 p-12 text-center text-slate-400">
        No candidate submissions found for this job posting yet.
      </div>
    );
  }

  // Sort candidates by final_score (or newest first)
  const sortedCandidates = [...candidates].sort((a, b) => {
    if (a.final_score !== null && b.final_score !== null) {
      return b.final_score - a.final_score;
    }
    return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
  });

  return (
    <div className="flex flex-col gap-4">
      {sortedCandidates.map((c, index) => {
        const statusColors = {
          COMPLETED: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
          PASSED: "bg-purple-500/10 text-purple-400 border-purple-500/30",
          REJECTED: "bg-rose-500/10 text-rose-400 border-rose-500/30",
          DISQUALIFIED: "bg-rose-600/20 text-rose-500 border-rose-600/40",
          PENDING: "bg-amber-500/10 text-amber-400 border-amber-500/30",
        }[c.status];

        // Physical 3D Z-index depth offset: top candidates float closer
        const zIndexOffset = Math.max(0, 10 - index);

        return (
          <motion.div
            key={c.id}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.05 }}
            onClick={() => onSelectCandidate(c)}
            style={{ zIndex: zIndexOffset }}
            whileHover={{ scale: 1.01, zIndex: 30 }}
            className="group relative flex cursor-pointer items-center justify-between overflow-hidden rounded-2xl border border-white/10 bg-slate-900/70 p-5 shadow-lg backdrop-blur-xl transition hover:border-purple-500/40 hover:shadow-[0_0_30px_rgba(147,51,234,0.15)]"
          >
            <div className="flex items-center gap-4">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-purple-500/10 font-extrabold text-purple-400 border border-purple-500/20">
                #{index + 1}
              </div>

              <div>
                <h4 className="font-bold text-white group-hover:text-purple-300 transition">
                  {c.name}
                </h4>
                <p className="text-xs text-slate-400">{c.email}</p>
              </div>
            </div>

            <div className="flex items-center gap-6">
              <span
                className={`rounded-full px-3 py-1 text-[10px] font-bold uppercase tracking-wider border ${statusColors}`}
              >
                {c.status}
              </span>

              <div className="text-right">
                <span className="text-[11px] uppercase tracking-wider text-slate-400">
                  AI Score
                </span>
                <p className="text-lg font-bold text-white">
                  {c.final_score !== null ? `${(c.final_score * 100).toFixed(0)}%` : "N/A"}
                </p>
              </div>

              <div className="text-purple-400 group-hover:translate-x-1 transition">
                →
              </div>
            </div>
          </motion.div>
        );
      })}
    </div>
  );
}
