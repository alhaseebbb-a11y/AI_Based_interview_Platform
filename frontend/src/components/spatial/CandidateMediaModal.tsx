"use client";

import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { CandidateResponse, API_BASE_URL, resolveMediaUrl } from "@/lib/api/client";
import { getAuthToken } from "@/lib/api/auth";

interface ResponseDetail {
  question_id: string;
  question_text: string;
  answer_text: string;
  ai_score: number | null;
  ai_feedback: string | null;
}

interface FeedbackDetail {
  id: string;
  candidate_id: string;
  rating: number;
  comment: string | null;
  created_at: string;
}

interface CandidateDetailsResponse {
  responses: ResponseDetail[];
  feedback?: FeedbackDetail | null;
}

interface CandidateMediaModalProps {
  candidate: CandidateResponse | null;
  onClose: () => void;
}

export function CandidateMediaModal({ candidate, onClose }: CandidateMediaModalProps) {
  const [details, setDetails] = useState<CandidateDetailsResponse | null>(null);

  useEffect(() => {
    async function fetchCandidateDetails() {
      if (!candidate) return;
      try {
        const token = getAuthToken();
        const headers: HeadersInit = token ? { Authorization: `Bearer ${token}` } : {};
        const res = await fetch(`${API_BASE_URL}/candidates/${candidate.id}/details`, { headers });
        if (res.ok) {
          const data = await res.json();
          setDetails(data);
        }
      } catch (err) {
        console.error("Failed to fetch candidate details", err);
      }
    }

    fetchCandidateDetails();
  }, [candidate]);

  if (!candidate) return null;

  return (
    <AnimatePresence>
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-6 backdrop-blur-md">
        <motion.div
          initial={{ scale: 0.9, opacity: 0, z: -100 }}
          animate={{ scale: 1, opacity: 1, z: 0 }}
          exit={{ scale: 0.9, opacity: 0, z: -100 }}
          className="relative max-h-[90vh] w-full max-w-5xl overflow-y-auto rounded-3xl border border-purple-500/30 bg-slate-900/95 p-8 shadow-[0_0_80px_rgba(168,85,247,0.3)]"
        >
          {/* Close button */}
          <button
            onClick={onClose}
            className="absolute top-6 right-6 flex h-10 w-10 items-center justify-center rounded-full border border-white/10 bg-slate-950/80 text-slate-400 hover:text-white transition"
          >
            ✕
          </button>

          {/* Header */}
          <div className="flex flex-col gap-1 border-b border-white/10 pb-6">
            <span className="text-xs font-semibold uppercase tracking-widest text-purple-400">
              Candidate Session Review
            </span>
            <h2 className="text-3xl font-extrabold text-white">{candidate.name}</h2>
            <p className="text-sm text-slate-400">{candidate.email}</p>
          </div>

          {/* Video & AI Feedback side-by-side grid */}
          <div className="mt-6 grid grid-cols-1 gap-8 lg:grid-cols-2">
            {/* Video Player */}
            <div className="flex flex-col gap-3">
              <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
                WebRTC Recorded Session Video
              </h3>
              {candidate.media_url ? (
                <div className="overflow-hidden rounded-2xl border border-white/10 bg-slate-950 shadow-xl">
                  <video
                    src={resolveMediaUrl(candidate.media_url) ?? undefined}
                    controls
                    preload="metadata"
                    playsInline
                    className="aspect-video w-full object-cover rounded-2xl bg-black"
                  >
                    <source src={resolveMediaUrl(candidate.media_url) ?? undefined} type="video/webm" />
                    Your browser does not support HTML5 video playback.
                  </video>
                </div>
              ) : (
                <div className="flex aspect-video w-full flex-col items-center justify-center rounded-2xl border border-white/10 bg-slate-950/80 p-6 text-center text-slate-400">
                  <span className="text-2xl mb-2">📹</span>
                  <p className="text-sm">WebRTC stream recording pending or unrecorded.</p>
                </div>
              )}

              {candidate.resume_url && (
                <a
                  href={candidate.resume_url}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-2 inline-flex items-center justify-center gap-2 rounded-xl border border-purple-500/30 bg-purple-950/30 py-2.5 text-xs font-semibold text-purple-300 transition hover:bg-purple-900/40"
                >
                  📄 View Candidate PDF Resume
                </a>
              )}

              {/* Candidate Experience Feedback */}
              <div className="mt-4 flex flex-col gap-3 rounded-2xl border border-purple-500/20 bg-slate-950/80 p-5 text-left shadow-xl">
                <div className="flex items-center justify-between border-b border-white/10 pb-3">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-amber-400">
                    Candidate Feedback
                  </h4>
                  {details?.feedback ? (
                    <div className="flex items-center gap-1.5 rounded-full border border-amber-500/30 bg-amber-950/40 px-3 py-1 font-bold text-amber-300 text-xs">
                      <span className="text-amber-400">
                        {"★".repeat(details.feedback.rating)}{"☆".repeat(5 - details.feedback.rating)}
                      </span>
                      <span>{details.feedback.rating}/5</span>
                    </div>
                  ) : null}
                </div>

                {details?.feedback ? (
                  <div className="flex flex-col gap-2">
                    {details.feedback.comment ? (
                      <p className="text-xs italic text-slate-200 bg-slate-900/70 p-3 rounded-xl border border-white/5 leading-relaxed">
                        &quot;{details.feedback.comment}&quot;
                      </p>
                    ) : (
                      <p className="text-xs text-slate-400 italic">No written comment provided.</p>
                    )}
                    <span className="text-[10px] text-slate-500 text-right">
                      Submitted: {new Date(details.feedback.created_at).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })}
                    </span>
                  </div>
                ) : (
                  <p className="text-xs text-slate-400 italic py-2">
                    No feedback submitted yet.
                  </p>
                )}
              </div>
            </div>

            {/* AI Question & Response Evaluation List */}
            <div className="flex flex-col gap-4">
              <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
                AI Answer Evaluations & Scores
              </h3>

              {details && details.responses && details.responses.length > 0 ? (
                <div className="flex flex-col gap-4 max-h-[50vh] overflow-y-auto pr-2">
                  {details.responses.map((resp, idx) => (
                    <div
                      key={resp.question_id || idx}
                      className="rounded-2xl border border-white/10 bg-slate-950/60 p-4 text-left shadow-lg"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-bold text-purple-400">
                          Q{idx + 1}: {resp.question_text}
                        </span>
                        {resp.ai_score !== undefined && resp.ai_score !== null && (
                          <span
                            className={`rounded-full px-2.5 py-0.5 text-xs font-bold border ${
                              resp.ai_score >= 0.7
                                ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/20"
                                : resp.ai_score >= 0.4
                                ? "bg-amber-500/10 text-amber-400 border-amber-500/20"
                                : "bg-rose-500/10 text-rose-400 border-rose-500/20"
                            }`}
                          >
                            Score: {(resp.ai_score * 100).toFixed(0)}%
                          </span>
                        )}

                      </div>

                      <p className="mt-3 text-sm italic text-slate-300 bg-slate-900/50 p-3 rounded-xl border border-white/5">
                        &quot;{resp.answer_text}&quot;
                      </p>

                      {resp.ai_feedback && (
                        <p className="mt-3 text-xs text-purple-300 bg-purple-950/20 p-3 rounded-xl border border-purple-500/10">
                          <span className="font-semibold text-purple-400">AI Feedback: </span>
                          {resp.ai_feedback}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <div className="rounded-2xl border border-white/10 bg-slate-950/40 p-6 text-center text-sm text-slate-400">
                  No evaluated answers recorded for this candidate yet.
                </div>
              )}
            </div>
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );
}
