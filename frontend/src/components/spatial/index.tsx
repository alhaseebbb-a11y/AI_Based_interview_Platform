"use client";

import dynamic from "next/dynamic";

export const SpatialScene = dynamic(
  () => import("@/components/spatial/SpatialScene").then((mod) => mod.SpatialScene),
  {
    ssr: false,
    loading: () => (
      <div className="flex h-48 items-center justify-center rounded-2xl border border-white/10 bg-white/5 text-sm text-slate-300">
        Loading spatial scene...
      </div>
    ),
  },
);

export { Dropzone3D } from "@/components/spatial/Dropzone3D";
export { InterviewRoom } from "@/components/spatial/InterviewRoom";
export { WebcamPanel } from "@/components/spatial/WebcamPanel";
export { ProctoringOverlay } from "@/components/spatial/ProctoringOverlay";
export { SpatialJobCard } from "@/components/spatial/SpatialJobCard";
export { CandidateLeaderboard } from "@/components/spatial/CandidateLeaderboard";
export { CandidateMediaModal } from "@/components/spatial/CandidateMediaModal";



