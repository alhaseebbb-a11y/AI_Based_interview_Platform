"use client";

import { use, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  completeMockInterview,
  getMockInterviewDetail,
  MockInterview,
  MockQuestion,
  submitMockQuestionAnswer,
} from "@/lib/api/client";

export default function ActiveMockInterviewPage({ params }: { params: Promise<{ id: string }> }) {
  const resolvedParams = use(params);
  const mockId = resolvedParams.id;
  const router = useRouter();

  const [mock, setMock] = useState<MockInterview | null>(null);
  const [questions, setQuestions] = useState<MockQuestion[]>([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [answerText, setAnswerText] = useState("");
  const [loading, setLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function loadData() {
      try {
        const detail = await getMockInterviewDetail(mockId);
        setMock(detail);
        if (detail.questions && detail.questions.length > 0) {
          setQuestions(detail.questions);
          // Find first unanswered question
          const firstUnanswered = detail.questions.findIndex((q) => !q.candidate_answer);
          if (firstUnanswered !== -1) {
            setCurrentIndex(firstUnanswered);
          } else if (detail.status === "COMPLETED") {
            router.push(`/candidate/mock-interview/${mockId}/results`);
          }
        }
      } catch (err) {
        console.error("Failed to load mock interview detail:", err);
        setError("Failed to load mock interview session.");
      } finally {
        setLoading(false);
      }
    }

    loadData();
  }, [mockId, router]);

  const handleSubmitAnswer = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!answerText.trim() || isSubmitting) return;

    const currentQ = questions[currentIndex];
    if (!currentQ) return;

    setIsSubmitting(true);
    setError(null);
    setStatusMessage("Evaluating answer with real AI...");

    try {
      await submitMockQuestionAnswer(mockId, currentQ.id, answerText);
      setAnswerText("");

      if (currentIndex + 1 < questions.length) {
        setCurrentIndex((prev) => prev + 1);
        setIsSubmitting(false);
      } else {
        setStatusMessage("Calculating final score & overall analysis...");
        await completeMockInterview(mockId);
        router.push(`/candidate/mock-interview/${mockId}/results`);
      }
    } catch (err) {
      console.error("Failed to submit mock answer:", err);
      setError(err instanceof Error ? err.message : "Failed to submit answer.");
      setIsSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="h-10 w-10 rounded-full border-4 border-purple-500 border-t-transparent animate-spin" />
          <p className="text-sm font-semibold text-purple-300">Loading Mock Interview...</p>
        </div>
      </div>
    );
  }

  if (error || questions.length === 0) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center p-6">
        <div className="max-w-md w-full rounded-3xl border border-rose-500/30 bg-slate-900/90 p-8 text-center flex flex-col gap-4">
          <h3 className="text-xl font-bold text-white">Session Notice</h3>
          <p className="text-xs text-slate-300">{error || "No questions found for this session."}</p>
          <button
            onClick={() => window.location.reload()}
            className="rounded-xl bg-purple-600 px-5 py-2.5 text-xs font-semibold text-white hover:bg-purple-500"
          >
            Retry Session
          </button>
        </div>
      </div>
    );
  }

  const currentQ = questions[currentIndex];

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col justify-center items-center py-10 px-6">
      <div className="w-full max-w-3xl flex flex-col gap-6">
        {/* Header Progress Bar */}
        <div className="flex items-center justify-between rounded-2xl border border-white/10 bg-slate-900/60 p-6 backdrop-blur-xl">
          <div>
            <span className="text-xs font-semibold uppercase tracking-widest text-purple-400">
              Mock Interview • {mock?.job_role}
            </span>
            <h2 className="text-lg font-bold text-white">
              Question {currentIndex + 1} of {questions.length}
            </h2>
          </div>
          <div className="text-right">
            <span className="text-xs font-medium text-slate-400">Progress</span>
            <p className="text-xl font-extrabold text-purple-400">
              Q{currentIndex + 1} / {questions.length}
            </p>
          </div>
        </div>

        {/* Clean Active Question Card */}
        <form onSubmit={handleSubmitAnswer} className="flex flex-col gap-6 rounded-3xl border border-white/10 bg-slate-900/80 p-8 shadow-2xl backdrop-blur-xl">
          <div className="flex flex-col gap-2">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Question #{currentIndex + 1}
            </span>
            <h3 className="text-xl font-bold text-white leading-relaxed">
              {currentQ.question_text}
            </h3>
          </div>

          <div className="flex flex-col gap-2">
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-300">
              Your Answer
            </label>
            <textarea
              value={answerText}
              onChange={(e) => setAnswerText(e.target.value)}
              rows={6}
              placeholder="Type your technical response in detail..."
              disabled={isSubmitting}
              className="w-full resize-none rounded-2xl border border-white/10 bg-slate-950 p-5 text-xs text-slate-100 placeholder-slate-500 outline-none transition focus:border-purple-500"
            />
          </div>

          {error && (
            <p className="text-xs font-semibold text-rose-400 text-center bg-rose-950/30 p-3 rounded-xl border border-rose-500/20">
              {error}
            </p>
          )}

          {isSubmitting && statusMessage && (
            <div className="flex items-center justify-center gap-3 rounded-xl bg-purple-950/30 p-3 border border-purple-500/20">
              <div className="h-4 w-4 rounded-full border-2 border-purple-400 border-t-transparent animate-spin" />
              <span className="text-xs font-medium text-purple-300">{statusMessage}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={isSubmitting || !answerText.trim()}
            className="w-full rounded-2xl bg-gradient-to-r from-purple-600 to-indigo-600 py-4 font-bold text-white shadow-[0_0_25px_rgba(147,51,234,0.4)] transition hover:scale-[1.01] active:scale-[0.99] disabled:opacity-50"
          >
            {isSubmitting
              ? "Evaluating Answer..."
              : currentIndex + 1 === questions.length
              ? "Submit Final Answer & Complete Mock Interview →"
              : "Submit Answer & Proceed to Next Question →"}
          </button>
        </form>
      </div>
    </div>
  );
}
