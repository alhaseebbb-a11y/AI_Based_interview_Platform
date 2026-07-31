"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { createMockInterview, generateMockQuestions } from "@/lib/api/client";

const JOB_ROLES = [
  "Python Developer",
  "Backend Developer",
  "Frontend Developer",
  "Full Stack Engineer",
  "Data Scientist",
  "Data Analyst",
  "Machine Learning Engineer",
  "Java Developer",
];

const QUESTION_COUNTS = [5, 10, 15, 20];

export default function NewMockInterviewPage() {
  const router = useRouter();
  const [selectedRole, setSelectedRole] = useState(JOB_ROLES[0]);
  const [questionCount, setQuestionCount] = useState(5);
  const [resumeFile, setResumeFile] = useState<File | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");
  const [error, setError] = useState<string | null>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      const ext = file.name.split(".").pop()?.toLowerCase();
      if (!["pdf", "docx", "doc", "txt"].includes(ext || "")) {
        setError("Unsupported file format. Please upload a PDF or DOCX resume.");
        setResumeFile(null);
        return;
      }
      setError(null);
      setResumeFile(file);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      setStatusMessage("Creating mock interview session...");
      const mock = await createMockInterview(selectedRole, questionCount, resumeFile);

      setStatusMessage("Parsing resume & generating questions with real Ollama AI...");
      await generateMockQuestions(mock.id);

      router.push(`/candidate/mock-interview/${mock.id}`);
    } catch (err) {
      console.error("Failed to start mock interview:", err);
      setError(err instanceof Error ? err.message : "Failed to start mock interview.");
      setIsSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col justify-center items-center py-12 px-6">
      <div className="w-full max-w-xl flex flex-col gap-6">
        <Link
          href="/candidate/dashboard"
          className="inline-flex items-center gap-2 text-xs font-semibold text-purple-400 hover:text-purple-300 w-fit"
        >
          ← Back to Candidate Dashboard
        </Link>

        <div className="rounded-3xl border border-white/10 bg-slate-900/80 p-8 shadow-2xl backdrop-blur-xl flex flex-col gap-6">
          <div className="flex flex-col gap-1 text-center">
            <span className="text-xs font-semibold uppercase tracking-widest text-purple-400">
              Technical Practice Module
            </span>
            <h2 className="text-2xl font-bold text-white">Start New Mock Interview</h2>
            <p className="text-xs text-slate-400">
              Configure your role and question count. The real AI will generate tailored questions based on your resume.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="flex flex-col gap-6">
            {/* Resume Upload */}
            <div className="flex flex-col gap-2">
              <label className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                1. Upload Resume <span className="text-slate-500">(PDF or DOCX)</span>
              </label>
              <div className="relative flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-white/15 bg-slate-950/60 p-6 text-center transition hover:border-purple-500/50">
                <input
                  type="file"
                  accept=".pdf,.docx,.doc,.txt"
                  onChange={handleFileChange}
                  className="absolute inset-0 cursor-pointer opacity-0"
                  disabled={isSubmitting}
                />
                <span className="text-2xl">📄</span>
                <p className="mt-2 text-xs font-semibold text-slate-200">
                  {resumeFile ? resumeFile.name : "Click or drag resume here to upload"}
                </p>
                <p className="text-[10px] text-slate-500 mt-1">Supports PDF & DOCX</p>
              </div>
            </div>

            {/* Job Role Selection */}
            <div className="flex flex-col gap-2">
              <label className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                2. Select Job Role
              </label>
              <select
                value={selectedRole}
                onChange={(e) => setSelectedRole(e.target.value)}
                disabled={isSubmitting}
                className="w-full rounded-xl border border-white/10 bg-slate-950 p-3.5 text-xs font-semibold text-slate-100 outline-none focus:border-purple-500"
              >
                {JOB_ROLES.map((role) => (
                  <option key={role} value={role}>
                    {role}
                  </option>
                ))}
              </select>
            </div>

            {/* Question Count Selection */}
            <div className="flex flex-col gap-2">
              <label className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                3. Number of Questions
              </label>
              <div className="grid grid-cols-4 gap-3">
                {QUESTION_COUNTS.map((count) => (
                  <button
                    key={count}
                    type="button"
                    onClick={() => setQuestionCount(count)}
                    disabled={isSubmitting}
                    className={`rounded-xl py-3 text-xs font-bold transition border ${
                      questionCount === count
                        ? "bg-purple-600 border-purple-500 text-white shadow-lg"
                        : "bg-slate-950 border-white/10 text-slate-400 hover:border-white/20 hover:text-slate-200"
                    }`}
                  >
                    {count} Questions
                  </button>
                ))}
              </div>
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
              disabled={isSubmitting}
              className="w-full rounded-2xl bg-gradient-to-r from-purple-600 to-indigo-600 py-4 font-bold text-white shadow-lg transition hover:scale-[1.01] active:scale-[0.99] disabled:opacity-50"
            >
              {isSubmitting ? "Generating Questions..." : "Start Mock Interview →"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
