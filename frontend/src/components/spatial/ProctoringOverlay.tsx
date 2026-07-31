"use client";

import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";

interface ProctoringOverlayProps {
  candidateId: string;
  onDisqualified: () => void;
}

export function ProctoringOverlay({ candidateId, onDisqualified }: ProctoringOverlayProps) {
  const [warningCount, setWarningCount] = useState(0);
  const [showWarningModal, setShowWarningModal] = useState(false);

  useEffect(() => {
    async function logViolation(eventType: "TAB_SWITCH" | "FOCUS_LOST") {
      try {
        const API_BASE_URL =
          process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";
        const response = await fetch(
          `${API_BASE_URL}/sessions/${candidateId}/events`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ event_type: eventType }),
          }
        );

        if (response.ok) {
          const data = await response.json();
          if (data.status === "disqualified" || !data.session_active) {
            onDisqualified();
          } else {
            setWarningCount((prev) => prev + 1);
            setShowWarningModal(true);
          }
        }
      } catch (err) {
        console.error("Failed to log proctoring violation", err);
      }
    }

    const handleVisibilityChange = () => {
      if (document.hidden) {
        logViolation("TAB_SWITCH");
      }
    };

    const handleBlur = () => {
      logViolation("FOCUS_LOST");
    };

    document.addEventListener("visibilitychange", handleVisibilityChange);
    window.addEventListener("blur", handleBlur);

    return () => {
      document.removeEventListener("visibilitychange", handleVisibilityChange);
      window.removeEventListener("blur", handleBlur);
    };
  }, [candidateId, onDisqualified]);

  return (
    <>
      {/* 3D Depth collapse harsh red outline overlay when warning is active */}
      {showWarningModal && (
        <div className="pointer-events-none fixed inset-0 z-50 border-[12px] border-rose-600/80 shadow-[inset_0_0_100px_rgba(225,29,72,0.6)] transition-all duration-300 animate-pulse" />
      )}

      <AnimatePresence>
        {showWarningModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-6 backdrop-blur-md">
            <motion.div
              initial={{ scale: 0.8, opacity: 0, rotateX: 20 }}
              animate={{ scale: 1, opacity: 1, rotateX: 0 }}
              exit={{ scale: 0.8, opacity: 0, rotateX: -20 }}
              className="relative max-w-md rounded-3xl border border-rose-500/40 bg-slate-900/95 p-8 text-center shadow-[0_0_80px_rgba(225,29,72,0.4)]"
            >
              {/* Shattered glass visual decoration overlay */}
              <div className="pointer-events-none absolute inset-0 overflow-hidden rounded-3xl opacity-20">
                <svg className="h-full w-full stroke-rose-500" strokeWidth="1">
                  <line x1="0" y1="0" x2="400" y2="400" />
                  <line x1="400" y1="0" x2="0" y2="400" />
                  <line x1="200" y1="0" x2="200" y2="400" />
                </svg>
              </div>

              <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-rose-500/20 text-rose-400 border border-rose-500/40 shadow-[0_0_30px_rgba(244,63,94,0.4)]">
                <svg className="h-9 w-9" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
              </div>

              <span className="mt-4 inline-block rounded-full bg-rose-500/20 px-4 py-1.5 text-xs font-bold uppercase tracking-widest text-rose-400 border border-rose-500/30">
                Proctoring Warning #{warningCount} / 2
              </span>

              <h3 className="mt-3 text-2xl font-extrabold text-white">
                Anti-Cheat Violation Detected
              </h3>

              <p className="mt-3 text-sm text-slate-300">
                Tab switching or window focus loss was logged by the proctoring monitor. Please maintain full focus on the interview room window.
              </p>

              <div className="mt-4 rounded-xl border border-rose-500/20 bg-rose-950/30 p-3 text-xs text-rose-300">
                ⚠️ A second offense will result in immediate session disqualification and termination.
              </div>

              <button
                onClick={() => setShowWarningModal(false)}
                className="mt-6 w-full rounded-2xl bg-rose-600 py-3.5 font-bold text-white shadow-[0_0_25px_rgba(225,29,72,0.5)] transition-all hover:bg-rose-500 hover:scale-[1.02] active:scale-[0.98]"
              >
                I Understand & Agree to Comply
              </button>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </>
  );
}
