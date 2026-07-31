"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import {
  getMockInterviewDetail,
  MockInterview,
  submitMockFeedback,
} from "@/lib/api/client";

export default function MockInterviewResultsPage({ params }: { params: Promise<{ id: string }> }) {
  const resolvedParams = use(params);
  const mockId = resolvedParams.id;

  const [mock, setMock] = useState<MockInterview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Feedback state
  const [rating, setRating] = useState(5);
  const [hoverRating, setHoverRating] = useState(0);
  const [comment, setComment] = useState("");
  const [feedbackSubmitting, setFeedbackSubmitting] = useState(false);
  const [feedbackSuccess, setFeedbackSuccess] = useState(false);
  const [feedbackError, setFeedbackError] = useState<string | null>(null);

  useEffect(() => {
    async function loadData() {
      try {
        const detail = await getMockInterviewDetail(mockId);
        setMock(detail);
        if (detail.feedback) {
          setFeedbackSuccess(true);
        }
      } catch (err) {
        console.error("Failed to load mock results:", err);
        setError("Failed to load mock interview results.");
      } finally {
        setLoading(false);
      }
    }

    loadData();
  }, [mockId]);

  const handleFeedbackSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFeedbackError(null);
    setFeedbackSubmitting(true);

    try {
      await submitMockFeedback(mockId, rating, comment);
      setFeedbackSuccess(true);
    } catch (err) {
      console.error("Failed to submit feedback:", err);
      setFeedbackError(err instanceof Error ? err.message : "Failed to submit feedback.");
    } finally {
      setFeedbackSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="h-10 w-10 rounded-full border-4 border-purple-500 border-t-transparent animate-spin" />
          <p className="text-sm font-semibold text-purple-300">Loading Evaluation Results...</p>
        </div>
      </div>
    );
  }

  if (error || !mock) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center p-6">
        <div className="max-w-md w-full rounded-3xl border border-rose-500/30 bg-slate-900/90 p-8 text-center flex flex-col gap-4">
          <h3 className="text-xl font-bold text-white">Evaluation Error</h3>
          <p className="text-xs text-slate-300">{error || "Could not retrieve session results."}</p>
          <Link
            href="/candidate/dashboard"
            className="rounded-xl bg-purple-600 px-5 py-2.5 text-xs font-semibold text-white hover:bg-purple-500"
          >
            Return to Dashboard
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 py-10 px-6">
      <div className="mx-auto max-w-4xl flex flex-col gap-8">
        <Link
          href="/candidate/dashboard"
          className="inline-flex items-center gap-2 text-xs font-semibold text-purple-400 hover:text-purple-300 w-fit"
        >
          ← Back to Candidate Dashboard
        </Link>

        {/* Header Final Score Banner */}
        <div className="rounded-3xl border border-purple-500/30 bg-gradient-to-r from-slate-900 via-purple-950/40 to-slate-900 p-8 shadow-2xl backdrop-blur-xl flex flex-col md:flex-row items-center justify-between gap-6">
          <div className="flex flex-col gap-2 text-center md:text-left">
            <span className="inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs font-semibold text-emerald-300 w-fit">
              ✓ Mock Interview Completed
            </span>
            <h1 className="text-3xl font-extrabold text-white">{mock.job_role}</h1>
            <p className="text-xs text-slate-400">
              Completed on {new Date(mock.created_at).toLocaleDateString()} • {mock.question_count} Questions Evaluated
            </p>
          </div>

          <div className="flex flex-col items-center justify-center rounded-2xl border border-purple-500/40 bg-purple-950/50 px-8 py-4 shadow-xl">
            <span className="text-xs font-semibold uppercase tracking-wider text-purple-300">
              Final Score
            </span>
            <span className="text-4xl font-black text-purple-400 mt-1">
              {mock.final_score !== null && mock.final_score !== undefined ? `${mock.final_score}` : "N/A"}
              <span className="text-lg text-slate-400 font-normal"> / 10</span>
            </span>
            <span className="text-[10px] font-bold text-emerald-400 mt-1 uppercase tracking-widest">
              {mock.overall_performance || "Good Performance"}
            </span>
          </div>
        </div>

        {/* Overall LLM Performance Analysis */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="rounded-2xl border border-white/10 bg-slate-900/60 p-5 flex flex-col gap-2">
            <h4 className="text-xs font-bold uppercase tracking-wider text-emerald-400 flex items-center gap-1.5">
              <span>💪</span> Key Strengths
            </h4>
            <p className="text-xs text-slate-300 leading-relaxed">
              {mock.strengths || "Demonstrated solid technical syntax and problem solving."}
            </p>
          </div>

          <div className="rounded-2xl border border-white/10 bg-slate-900/60 p-5 flex flex-col gap-2">
            <h4 className="text-xs font-bold uppercase tracking-wider text-amber-400 flex items-center gap-1.5">
              <span>🎯</span> Areas to Improve
            </h4>
            <p className="text-xs text-slate-300 leading-relaxed">
              {mock.areas_to_improve || "Focus on edge case handling and framework depth."}
            </p>
          </div>

          <div className="rounded-2xl border border-white/10 bg-slate-900/60 p-5 flex flex-col gap-2">
            <h4 className="text-xs font-bold uppercase tracking-wider text-purple-400 flex items-center gap-1.5">
              <span>📚</span> Recommended Prep
            </h4>
            <p className="text-xs text-slate-300 leading-relaxed">
              {mock.recommended_prep || "Review system design concepts and core language specs."}
            </p>
          </div>
        </div>

        {/* Question-by-Question Evaluation Breakdown */}
        <div className="flex flex-col gap-6">
          <h3 className="text-xl font-bold text-white flex items-center gap-2">
            <span>📝</span> Question-Wise Evaluation
          </h3>

          {mock.questions && mock.questions.map((q) => (
            <div
              key={q.id}
              className="rounded-3xl border border-white/10 bg-slate-900/80 p-6 shadow-xl flex flex-col gap-5 backdrop-blur-xl"
            >
              <div className="flex items-center justify-between border-b border-white/10 pb-4">
                <span className="text-xs font-bold uppercase tracking-widest text-purple-400">
                  Question #{q.question_number}
                </span>
                <span className="rounded-full border border-purple-500/30 bg-purple-500/10 px-3 py-1 text-xs font-extrabold text-purple-300">
                  Score: {q.ai_score !== null && q.ai_score !== undefined ? `${q.ai_score} / 10` : "N/A"}
                </span>
              </div>

              {/* Question Text */}
              <div>
                <h4 className="text-sm font-bold text-white leading-relaxed">
                  {q.question_text}
                </h4>
              </div>

              {/* Candidate Answer */}
              <div className="flex flex-col gap-1.5 rounded-2xl border border-white/5 bg-slate-950 p-4">
                <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                  Your Submitted Answer
                </span>
                <p className="text-xs text-slate-200 whitespace-pre-wrap leading-relaxed">
                  {q.candidate_answer || "No response provided."}
                </p>
              </div>

              {/* Expected Answer (Independent LLM Reference) */}
              <div className="flex flex-col gap-1.5 rounded-2xl border border-emerald-500/20 bg-emerald-950/20 p-4">
                <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-400">
                  Expected Technical Answer (Reference)
                </span>
                <p className="text-xs text-emerald-200/90 whitespace-pre-wrap leading-relaxed font-mono">
                  {q.expected_answer || "Standard reference technical solution."}
                </p>
              </div>

              {/* AI Feedback */}
              <div className="flex flex-col gap-1.5 rounded-2xl border border-purple-500/20 bg-purple-950/20 p-4">
                <span className="text-[10px] font-bold uppercase tracking-wider text-purple-300">
                  AI Detailed Evaluation
                </span>
                <p className="text-xs text-purple-200/90 leading-relaxed">
                  {q.ai_feedback || "Evaluation complete."}
                </p>
              </div>
            </div>
          ))}
        </div>

        {/* Candidate Feedback Section */}
        <div className="rounded-3xl border border-purple-500/30 bg-slate-900/90 p-8 shadow-2xl backdrop-blur-xl flex flex-col gap-6">
          <div className="flex flex-col gap-1 text-center">
            <h3 className="text-lg font-bold text-white">How was your mock interview experience?</h3>
            <p className="text-xs text-slate-400">Rate your overall experience from 1 to 5 stars</p>
          </div>

          {feedbackSuccess ? (
            <div className="rounded-2xl border border-emerald-500/30 bg-emerald-950/40 p-6 text-center flex flex-col items-center gap-2">
              <span className="text-2xl">🎉</span>
              <h4 className="text-sm font-bold text-emerald-300">Thank you for your feedback!</h4>
              <p className="text-xs text-emerald-400/80">
                Your practice feedback has been saved successfully.
              </p>
            </div>
          ) : (
            <form onSubmit={handleFeedbackSubmit} className="flex flex-col gap-6">
              {/* Star Selector */}
              <div className="flex items-center justify-center gap-2">
                {[1, 2, 3, 4, 5].map((star) => (
                  <button
                    key={star}
                    type="button"
                    onClick={() => setRating(star)}
                    onMouseEnter={() => setHoverRating(star)}
                    onMouseLeave={() => setHoverRating(0)}
                    className="text-3xl transition hover:scale-125 focus:outline-none"
                  >
                    <span
                      className={
                        (hoverRating || rating) >= star
                          ? "text-amber-400 drop-shadow-[0_0_8px_rgba(251,191,36,0.5)]"
                          : "text-slate-600"
                      }
                    >
                      ★
                    </span>
                  </button>
                ))}
              </div>

              {/* Written Feedback Textarea */}
              <div className="flex flex-col gap-1.5">
                <label className="text-xs font-semibold text-slate-300">
                  Additional Feedback <span className="text-slate-500">(Optional)</span>
                </label>
                <textarea
                  value={comment}
                  onChange={(e) => setComment(e.target.value.slice(0, 1000))}
                  placeholder="Tell us what went well or how we can improve mock practice..."
                  rows={3}
                  className="w-full rounded-xl border border-white/10 bg-slate-950 p-4 text-xs text-slate-100 placeholder-slate-500 focus:border-purple-500 outline-none resize-none"
                />
                <span className="text-right text-[10px] text-slate-500">
                  {comment.length}/1000 characters
                </span>
              </div>

              {feedbackError && (
                <p className="text-xs font-semibold text-rose-400 text-center bg-rose-950/30 p-2 rounded-lg border border-rose-500/20">
                  {feedbackError}
                </p>
              )}

              <button
                type="submit"
                disabled={feedbackSubmitting}
                className="w-full rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 py-3 font-semibold text-white shadow-lg transition hover:scale-[1.01] active:scale-[0.99] disabled:opacity-50"
              >
                {feedbackSubmitting ? "Submitting Feedback..." : "Submit Feedback"}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
