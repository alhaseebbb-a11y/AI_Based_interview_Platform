"use client";

import { motion, useMotionValue, useTransform, useSpring } from "framer-motion";
import { JobResponse } from "@/lib/api/client";

interface SpatialJobCardProps {
  job: JobResponse;
  candidateCount?: number;
  isSelected?: boolean;
  onSelectJob?: (jobId: string) => void;
}

export function SpatialJobCard({
  job,
  candidateCount = 0,
  isSelected = false,
  onSelectJob,
}: SpatialJobCardProps) {
  const mouseX = useMotionValue(0);
  const mouseY = useMotionValue(0);

  const rotateXSmooth = useSpring(useTransform(mouseY, [-0.5, 0.5], [12, -12]), {
    stiffness: 300,
    damping: 20,
  });
  const rotateYSmooth = useSpring(useTransform(mouseX, [-0.5, 0.5], [-12, 12]), {
    stiffness: 300,
    damping: 20,
  });

  const handleMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    mouseX.set(x);
    mouseY.set(y);
  };

  const handleMouseLeave = () => {
    mouseX.set(0);
    mouseY.set(0);
  };

  return (
    <div className="perspective-1000 w-full cursor-pointer">
      <motion.div
        style={{
          rotateX: rotateXSmooth,
          rotateY: rotateYSmooth,
          transformStyle: "preserve-3d",
        }}
        onMouseMove={handleMouseMove}
        onMouseLeave={handleMouseLeave}
        onClick={() => onSelectJob && onSelectJob(job.id)}
        whileHover={{ scale: 1.02 }}
        whileTap={{ scale: 0.98 }}
        className={`relative overflow-hidden rounded-3xl border p-6 transition-all duration-300 ${
          isSelected
            ? "border-purple-500 bg-purple-950/40 shadow-[0_0_40px_rgba(168,85,247,0.3)]"
            : "border-white/10 bg-slate-900/60 hover:border-purple-500/50 hover:shadow-[0_0_30px_rgba(147,51,234,0.2)]"
        } backdrop-blur-xl`}
      >
        {/* Metallic sheen overlay */}
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-tr from-white/5 via-purple-500/5 to-transparent opacity-60" />

        <div style={{ transform: "translateZ(25px)" }} className="relative z-10 flex flex-col gap-4">
          <div className="flex items-start justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full bg-purple-500/10 px-3 py-1 text-[11px] font-bold uppercase tracking-wider text-purple-400 border border-purple-500/20">
                Threshold: {job.match_threshold}%
              </span>
              <span className="rounded-full bg-indigo-500/10 px-3 py-1 text-[11px] font-bold uppercase tracking-wider text-indigo-400 border border-indigo-500/20">
                {job.num_questions ?? 10} Questions
              </span>
            </div>
            <span className="text-xs text-slate-400 whitespace-nowrap">
              {new Date(job.created_at).toLocaleDateString()}
            </span>
          </div>


          <div>
            <h3 className="text-xl font-bold text-white">{job.title}</h3>
            <p className="mt-1.5 line-clamp-2 text-sm text-slate-300">
              {job.description}
            </p>
          </div>

          <div className="flex items-center justify-between border-t border-white/10 pt-4">
            <div className="flex items-center gap-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-purple-500/20 text-purple-300 font-bold text-xs">
                {candidateCount}
              </div>
              <span className="text-xs text-slate-400 font-medium">Candidates</span>
            </div>

            <button
              onClick={(e) => {
                e.stopPropagation();
                navigator.clipboard.writeText(job.interview_url);
                alert("Copied interview link to clipboard!");
              }}
              className="rounded-xl border border-white/10 bg-slate-950/60 px-3 py-1.5 text-xs font-semibold text-slate-300 transition hover:border-purple-500 hover:text-white"
            >
              🔗 Copy URL
            </button>
          </div>
        </div>
      </motion.div>
    </div>
  );
}
