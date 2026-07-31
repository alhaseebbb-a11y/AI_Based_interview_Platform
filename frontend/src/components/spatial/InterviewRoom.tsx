"use client";

import { useState, useEffect, useRef } from "react";
import { Canvas } from "@react-three/fiber";
import { Float, MeshDistortMaterial, Sphere } from "@react-three/drei";
import { WebcamPanel } from "./WebcamPanel";
import { ProctoringOverlay } from "./ProctoringOverlay";
import { API_BASE_URL, submitInterviewFeedback, getInterviewFeedback } from "@/lib/api/client";
import { getAuthToken } from "@/lib/api/auth";

interface QuestionItem {
  id: string;
  question_text: string;
  order_index: number;
}

interface InterviewRoomProps {
  candidateId: string;
  initialQuestions?: string[];
}

function AIAvatarOrb({ isTyping }: { isTyping: boolean }) {
  return (
    <Float speed={isTyping ? 3 : 1.2} rotationIntensity={0.8} floatIntensity={1.5}>
      <Sphere args={[1, 64, 64]} scale={isTyping ? 1.25 : 1.0}>
        <MeshDistortMaterial
          color={isTyping ? "#c084fc" : "#8b5cf6"}
          attach="material"
          distort={isTyping ? 0.6 : 0.25}
          speed={isTyping ? 4 : 1.5}
          roughness={0.1}
        />
      </Sphere>
    </Float>
  );
}

export function InterviewRoom({ candidateId, initialQuestions = [] }: InterviewRoomProps) {
  const [questions, setQuestions] = useState<QuestionItem[]>(() => {
    if (initialQuestions && initialQuestions.length > 0) {
      return initialQuestions.map((q, idx) => ({
        id: `temp-${idx}`,
        question_text: q,
        order_index: idx,
      }));
    }
    return [];
  });
  const [isLoading, setIsLoading] = useState<boolean>(!initialQuestions || initialQuestions.length === 0);
  const [error, setError] = useState<string | null>(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [answerText, setAnswerText] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  const [isCompleted, setIsCompleted] = useState(false);
  const [isDisqualified, setIsDisqualified] = useState(false);
  const typingTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Candidate feedback state
  const [feedbackRating, setFeedbackRating] = useState(5);
  const [hoverRating, setHoverRating] = useState(0);
  const [feedbackComment, setFeedbackComment] = useState("");
  const [feedbackSubmitted, setFeedbackSubmitted] = useState(false);
  const [feedbackSubmitting, setFeedbackSubmitting] = useState(false);
  const [feedbackError, setFeedbackError] = useState<string | null>(null);

  const handleFeedbackSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (feedbackSubmitting || feedbackSubmitted) return;
    if (feedbackRating < 1 || feedbackRating > 5) {
      setFeedbackError("Please select a rating between 1 and 5 stars.");
      return;
    }

    setFeedbackSubmitting(true);
    setFeedbackError(null);

    try {
      await submitInterviewFeedback(candidateId, feedbackRating, feedbackComment);
      setFeedbackSubmitted(true);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to submit feedback.";
      if (msg.toLowerCase().includes("already")) {
        setFeedbackSubmitted(true);
      } else {
        setFeedbackError(msg);
      }
    } finally {
      setFeedbackSubmitting(false);
    }
  };

  useEffect(() => {
    let isMounted = true;

    async function fetchQuestions() {
      try {
        setIsLoading(true);
        setError(null);
        const token = getAuthToken();
        const headers: HeadersInit = token ? { Authorization: `Bearer ${token}` } : {};
        const res = await fetch(`${API_BASE_URL}/sessions/${candidateId}/questions`, { headers });
        if (res.ok) {
          const data = await res.json();
          if (isMounted && data && Array.isArray(data) && data.length > 0) {
            setQuestions(data);
            setIsLoading(false);
            return;
          }
        }
      } catch (err) {
        console.error("Failed to fetch session questions", err);
      }

      if (isMounted) {
        if (initialQuestions && initialQuestions.length > 0) {
          setQuestions(
            initialQuestions.map((q, idx) => ({
              id: `temp-${idx}`,
              question_text: q,
              order_index: idx,
            }))
          );
          setError(null);
        } else {
          setError(
            "No technical interview questions could be loaded for this session. Please check that Ollama/LLM service is running and try again."
          );
        }
        setIsLoading(false);
      }
    }

    fetchQuestions();
    return () => {
      isMounted = false;
    };
  }, [candidateId, initialQuestions]);

  const handlePreventClipboard = (e: React.SyntheticEvent) => {
    e.preventDefault();
  };

  const handleAnswerChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setAnswerText(e.target.value);
    setIsTyping(true);
    if (typingTimerRef.current) clearTimeout(typingTimerRef.current);
    typingTimerRef.current = setTimeout(() => setIsTyping(false), 800);
  };

  const handleSubmitAnswer = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!answerText.trim() || isSubmitting) return;

    setIsSubmitting(true);
    const currentQ = questions[currentIndex];
    const token = getAuthToken();
    const authHeaders: HeadersInit = {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };

    try {
      await fetch(`${API_BASE_URL}/sessions/${candidateId}/answers`, {
        method: "POST",
        headers: authHeaders,
        body: JSON.stringify({
          question_id: currentQ?.id ?? `temp-${currentIndex}`,
          answer_text: answerText,
        }),
      }).catch((err) => console.warn("Backend save answer notice:", err));

      setAnswerText("");

      if (currentIndex + 1 < questions.length) {
        setCurrentIndex((prev) => prev + 1);
      } else {
        await fetch(`${API_BASE_URL}/sessions/${candidateId}/evaluate-final`, {
          method: "POST",
          headers: token ? { Authorization: `Bearer ${token}` } : {},
        }).catch((err) => console.warn("Backend evaluate-final notice:", err));
        setIsCompleted(true);
      }
    } catch (err) {
      console.warn("Submit answer fallback notice:", err);
      setAnswerText("");
      if (currentIndex + 1 < questions.length) {
        setCurrentIndex((prev) => prev + 1);
      } else {
        setIsCompleted(true);
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  // 1. DISQUALIFIED SCREEN
  if (isDisqualified) {
    return (
      <div className="mx-auto my-12 max-w-xl rounded-3xl border border-rose-600/50 bg-slate-950 p-10 text-center shadow-[0_0_100px_rgba(225,29,72,0.5)]">
        <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-3xl bg-rose-600/20 text-rose-500 border border-rose-500/40 shadow-[0_0_40px_rgba(225,29,72,0.6)]">
          <svg className="h-10 w-10" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M18.364 18.364A9 9 0 005.636 5.636m12.728 12.728A9 9 0 015.636 5.636m12.728 12.728L5.636 5.636" />
          </svg>
        </div>
        <h2 className="mt-6 text-3xl font-extrabold text-white">Interview Terminated</h2>
        <p className="mt-3 text-rose-300">
          This session has been disqualified due to multiple proctoring violations (tab switching or focus loss).
        </p>
        <p className="mt-6 text-xs text-slate-500">
          Your response data and session audit log have been locked and submitted to the recruiter.
        </p>
      </div>
    );
  }

  // 2. COMPLETED SCREEN
  if (isCompleted) {
    return (
      <div className="mx-auto my-12 max-w-xl rounded-3xl border border-purple-500/30 bg-slate-900/90 p-10 text-center shadow-[0_0_80px_rgba(168,85,247,0.3)] backdrop-blur-xl">
        <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-3xl bg-purple-500/20 text-purple-400 border border-purple-500/40 shadow-[0_0_40px_rgba(168,85,247,0.5)]">
          <svg className="h-10 w-10" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 13l4 4L19 7" />
          </svg>
        </div>
        <h2 className="mt-6 text-3xl font-extrabold text-white">Interview Complete!</h2>
        <p className="mt-3 text-slate-300">
          Thank you for completing your technical interview session. Your responses and media recordings have been securely submitted to the recruiter evaluation pipeline.
        </p>

        {/* Candidate Feedback Section */}
        <div className="mt-8 border-t border-white/10 pt-6 text-left">
          {feedbackSubmitted ? (
            <div className="rounded-2xl border border-emerald-500/30 bg-emerald-950/30 p-6 text-center shadow-lg">
              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-emerald-500/20 text-emerald-400 text-xl font-bold">
                ✓
              </div>
              <h3 className="mt-3 text-lg font-bold text-emerald-300">Thank you for your feedback!</h3>
              <p className="mt-1 text-xs text-slate-300">
                Your rating and experience comments have been saved and shared with the recruiter.
              </p>
            </div>
          ) : (
            <form onSubmit={handleFeedbackSubmit} className="flex flex-col gap-4 rounded-2xl border border-purple-500/20 bg-slate-950/60 p-6">
              <div className="text-center">
                <h3 className="text-lg font-bold text-white">How was your interview experience?</h3>
                <p className="text-xs text-slate-400">Rate your overall experience from 1 to 5 stars</p>
              </div>

              {/* Star Rating Selector */}
              <div className="flex justify-center gap-2 py-2">
                {[1, 2, 3, 4, 5].map((star) => {
                  const active = star <= (hoverRating || feedbackRating);
                  return (
                    <button
                      key={star}
                      type="button"
                      onClick={() => setFeedbackRating(star)}
                      onMouseEnter={() => setHoverRating(star)}
                      onMouseLeave={() => setHoverRating(0)}
                      className="text-3xl transition transform hover:scale-125 focus:outline-none"
                    >
                      <span className={active ? "text-amber-400 drop-shadow-[0_0_10px_rgba(251,191,36,0.6)]" : "text-slate-600"}>
                        ★
                      </span>
                    </button>
                  );
                })}
              </div>

              {/* Written Feedback Textarea */}
              <div className="flex flex-col gap-1.5">
                <label className="text-xs font-semibold text-slate-300">
                  Additional Feedback <span className="text-slate-500">(Optional)</span>
                </label>
                <textarea
                  value={feedbackComment}
                  onChange={(e) => setFeedbackComment(e.target.value.slice(0, 1000))}
                  placeholder="Tell us what went well or how we can improve..."
                  rows={3}
                  className="w-full rounded-xl border border-white/10 bg-slate-900 px-4 py-3 text-xs text-slate-100 placeholder-slate-500 focus:border-purple-500 focus:outline-none resize-none"
                />
                <span className="text-right text-[10px] text-slate-500">
                  {feedbackComment.length}/1000 characters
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

        <p className="mt-6 text-xs text-slate-500">
          You may now close this browser tab.
        </p>
      </div>
    );
  }

  // 3. LOADING STATE SCREEN
  if (isLoading) {
    return (
      <div className="mx-auto my-16 max-w-xl rounded-3xl border border-purple-500/20 bg-slate-900/80 p-12 text-center shadow-2xl backdrop-blur-xl">
        <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-3xl bg-purple-600/20 border border-purple-500/30 animate-pulse">
          <div className="h-10 w-10 rounded-full border-4 border-purple-400 border-t-transparent animate-spin" />
        </div>
        <h3 className="mt-6 text-2xl font-bold text-white">Preparing Technical Interview...</h3>
        <p className="mt-2 text-sm text-purple-300">
          AI Evaluator is loading your session questions.
        </p>
      </div>
    );
  }

  // 4. ERROR STATE SCREEN (NO QUESTIONS AVAILABLE)
  if (error || questions.length === 0) {
    return (
      <div className="mx-auto my-12 max-w-xl rounded-3xl border border-amber-500/30 bg-slate-900/90 p-10 text-center shadow-2xl backdrop-blur-xl">
        <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-amber-500/10 text-amber-400 border border-amber-500/20">
          <svg className="h-8 w-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
        </div>
        <h3 className="mt-4 text-xl font-bold text-white">Interview Questions Unavailable</h3>
        <p className="mt-2 text-sm text-slate-300">
          {error || "No technical questions could be retrieved for this candidate session."}
        </p>
        <button
          onClick={() => window.location.reload()}
          className="mt-6 inline-flex items-center gap-2 rounded-xl bg-purple-600 px-6 py-3 font-semibold text-white transition hover:bg-purple-500"
        >
          🔄 Refresh Session
        </button>
      </div>
    );
  }

  const currentQuestion = questions[currentIndex];

  return (
    <div className="relative min-h-[80vh] w-full">
      {/* Floating Webcam Glass Feed & Anti-Cheat Proctoring Monitor */}
      <WebcamPanel candidateId={candidateId} />
      <ProctoringOverlay candidateId={candidateId} onDisqualified={() => setIsDisqualified(true)} />

      {/* Main Spatial Stage */}
      <div className="mx-auto flex max-w-4xl flex-col gap-8 py-6">
        {/* Top AI Avatar Canvas & Progress */}
        <div className="flex items-center justify-between rounded-2xl border border-white/10 bg-slate-900/60 p-6 backdrop-blur-xl">
          <div className="flex items-center gap-4">
            <div className="h-20 w-20 overflow-hidden rounded-2xl border border-purple-500/30 bg-slate-950/80">
              <Canvas camera={{ position: [0, 0, 3.5], fov: 45 }}>
                <ambientLight intensity={0.7} />
                <pointLight position={[3, 3, 3]} intensity={1.5} />
                <AIAvatarOrb isTyping={isTyping} />
              </Canvas>
            </div>
            <div>
              <span className="text-xs font-semibold uppercase tracking-widest text-purple-400">
                AI Evaluator Active
              </span>
              <h3 className="text-lg font-bold text-white">
                {isTyping ? "AI Listening & Analyzing Input..." : "Awaiting Candidate Response"}
              </h3>
            </div>
          </div>

          <div className="text-right">
            <span className="text-xs font-medium text-slate-400">Progress</span>
            <p className="text-xl font-extrabold text-purple-400">
              Q{currentIndex + 1} / {questions.length}
            </p>
          </div>
        </div>

        {/* Question Card */}
        {currentQuestion && (
          <form onSubmit={handleSubmitAnswer} className="flex flex-col gap-6 rounded-3xl border border-white/10 bg-slate-900/80 p-8 shadow-2xl backdrop-blur-xl">
            <div className="flex flex-col gap-2">
              <span className="text-xs font-semibold uppercase tracking-widest text-slate-400">
                Question #{currentIndex + 1} of {questions.length}
              </span>
              <h2 className="text-2xl font-bold text-white">
                {currentQuestion.question_text}
              </h2>
            </div>

            <div className="flex flex-col gap-2">
              <div className="flex items-center justify-between text-xs text-slate-400">
                <label className="font-medium uppercase tracking-wider text-slate-300">
                  Your Answer
                </label>
                <span className="text-rose-400/80">🔒 Anti-Cheat Protected (Copy/Paste Blocked)</span>
              </div>
              <textarea
                value={answerText}
                onChange={handleAnswerChange}
                onCopy={handlePreventClipboard}
                onCut={handlePreventClipboard}
                onPaste={handlePreventClipboard}
                onContextMenu={handlePreventClipboard}
                rows={6}
                placeholder="Type your technical response here in detail..."
                className="w-full resize-none rounded-2xl border border-white/10 bg-slate-950/80 p-5 text-slate-100 placeholder-slate-500 outline-none transition focus:border-purple-500 focus:ring-1 focus:ring-purple-500"
                disabled={isSubmitting}
              />
            </div>

            <button
              type="submit"
              disabled={isSubmitting || !answerText.trim()}
              className="w-full rounded-2xl bg-gradient-to-r from-purple-600 to-indigo-600 py-4 font-semibold text-white shadow-[0_0_25px_rgba(147,51,234,0.4)] transition-all hover:scale-[1.01] hover:shadow-[0_0_35px_rgba(147,51,234,0.6)] active:scale-[0.99] disabled:opacity-50 disabled:pointer-events-none"
            >
              {isSubmitting
                ? "Saving Response to Database..."
                : currentIndex + 1 === questions.length
                ? "Submit Final Answer & Complete Interview →"
                : "Submit Answer & Proceed to Next Question →"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
