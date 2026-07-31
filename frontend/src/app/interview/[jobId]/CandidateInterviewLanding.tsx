"use client";

import { useState } from "react";

import { Dropzone3D } from "@/components/spatial/Dropzone3D";
import { InterviewRoom } from "@/components/spatial/InterviewRoom";
import { applyCandidate, CandidateApplyResult } from "@/lib/api/client";

interface CandidateInterviewLandingProps {
  jobId: string;
}

export function CandidateInterviewLanding({ jobId }: CandidateInterviewLandingProps) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isScanning, setIsScanning] = useState(false);
  const [result, setResult] = useState<CandidateApplyResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [inInterviewRoom, setInInterviewRoom] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !email.trim() || !selectedFile) {
      setError("Please fill out your name, email, and upload your PDF resume.");
      return;
    }

    setError(null);
    setIsScanning(true);

    try {
      const applyResult = await applyCandidate(jobId, name, email, selectedFile);
      setResult(applyResult);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to process application.");
    } finally {
      setIsScanning(false);
    }
  };

  if (inInterviewRoom && result) {
    return (
      <InterviewRoom
        candidateId={result.candidate_id}
        initialQuestions={result.questions}
      />
    );
  }

  // 1. REJECTED SCREENING VIEW
  if (result && result.status === "REJECTED") {
    return (
      <div className="mx-auto max-w-2xl rounded-3xl border border-rose-500/20 bg-slate-900/80 p-8 text-center shadow-2xl backdrop-blur-xl">
        <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-rose-500/10 text-rose-400 border border-rose-500/20 shadow-[0_0_30px_rgba(244,63,94,0.3)]">
          <svg className="h-8 w-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </div>
        <span className="mt-6 inline-block rounded-full bg-rose-500/10 px-4 py-1.5 text-xs font-semibold uppercase tracking-widest text-rose-400 border border-rose-500/20">
          Screening Status: Rejected
        </span>
        <h2 className="mt-4 text-2xl font-bold text-white">Application Update</h2>
        <p className="mt-3 text-slate-300">
          Thank you for taking the time to apply. Based on our AI resume analysis against the job requirements, your match score did not meet the minimum threshold for this role.
        </p>

        <div className="my-6 rounded-2xl border border-white/10 bg-slate-950/50 p-6 text-left">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-400">Resume Match Score</span>
            <span className="text-lg font-bold text-rose-400">{result.match_score}%</span>
          </div>
          <div className="mt-2 h-2.5 w-full overflow-hidden rounded-full bg-slate-800">
            <div className="h-full bg-rose-500 transition-all duration-500" style={{ width: `${result.match_score}%` }} />
          </div>
          <p className="mt-4 text-sm text-slate-400">
            <span className="font-semibold text-slate-200">AI Screening Feedback: </span>
            {result.reason}
          </p>
        </div>

        <p className="text-xs text-slate-500">
          This session has been concluded. We encourage you to apply for future positions.
        </p>
      </div>
    );
  }

  // 2. PASSED SCREENING VIEW
  if (result && result.status === "PASSED") {
    return (
      <div className="mx-auto max-w-2xl rounded-3xl border border-emerald-500/20 bg-slate-900/80 p-8 text-center shadow-2xl backdrop-blur-xl">
        <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 shadow-[0_0_30px_rgba(16,185,129,0.3)]">
          <svg className="h-8 w-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 13l4 4L19 7" />
          </svg>
        </div>
        <span className="mt-6 inline-block rounded-full bg-emerald-500/10 px-4 py-1.5 text-xs font-semibold uppercase tracking-widest text-emerald-400 border border-emerald-500/20">
          Screening Status: Passed
        </span>
        <h2 className="mt-4 text-2xl font-bold text-white">Congratulations, {name}!</h2>
        <p className="mt-3 text-slate-300">
          Your resume successfully passed the AI screening gate. Tailored technical interview questions have been generated for your session.
        </p>

        <div className="my-6 rounded-2xl border border-white/10 bg-slate-950/50 p-6 text-left">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-400">Resume Match Score</span>
            <span className="text-lg font-bold text-emerald-400">{result.match_score}%</span>
          </div>
          <div className="mt-2 h-2.5 w-full overflow-hidden rounded-full bg-slate-800">
            <div className="h-full bg-emerald-500 transition-all duration-500" style={{ width: `${result.match_score}%` }} />
          </div>
          <p className="mt-4 text-sm text-slate-400">
            <span className="font-semibold text-slate-200">AI Assessment: </span>
            {result.reason}
          </p>

          <div className="mt-6 rounded-xl border border-purple-500/20 bg-purple-950/30 p-4 text-left">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-purple-300">
              <span>🎯</span> Sequential Question Protocol
            </div>
            <p className="mt-2 text-xs text-slate-300">
              Questions are presented <strong>one by one</strong>. Each question will be revealed only after you submit your complete response for the current question.
            </p>
          </div>
        </div>


        <button
          onClick={() => setInInterviewRoom(true)}
          className="w-full rounded-2xl bg-gradient-to-r from-purple-600 to-indigo-600 py-4 font-semibold text-white shadow-[0_0_25px_rgba(147,51,234,0.4)] transition-all hover:scale-[1.02] hover:shadow-[0_0_35px_rgba(147,51,234,0.6)] active:scale-[0.98]"
        >
          Proceed to Hardware & Proctoring Setup →
        </button>
      </div>
    );
  }


  // 3. CANDIDATE APPLICATION FORM VIEW
  return (
    <form onSubmit={handleSubmit} className="mx-auto flex max-w-2xl flex-col gap-6 rounded-3xl border border-white/10 bg-slate-900/60 p-8 shadow-2xl backdrop-blur-xl">
      <div className="border-b border-white/10 pb-4">
        <h2 className="text-2xl font-bold text-white">Candidate Registration</h2>
        <p className="mt-1 text-sm text-slate-400">
          Enter your details and upload your PDF resume to initiate the AI technical screening gate.
        </p>
      </div>

      {error && (
        <div className="rounded-2xl border border-rose-500/30 bg-rose-950/40 p-4 text-sm text-rose-300">
          {error}
        </div>
      )}

      <div className="flex flex-col gap-2">
        <label className="text-xs font-medium uppercase tracking-wider text-slate-300">Full Name</label>
        <input
          type="text"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="e.g. Jane Doe"
          className="rounded-xl border border-white/10 bg-slate-950/60 px-4 py-3 text-white placeholder-slate-500 outline-none transition focus:border-purple-500 focus:ring-1 focus:ring-purple-500"
          disabled={isScanning}
        />
      </div>

      <div className="flex flex-col gap-2">
        <label className="text-xs font-medium uppercase tracking-wider text-slate-300">Email Address</label>
        <input
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="e.g. jane.doe@example.com"
          className="rounded-xl border border-white/10 bg-slate-950/60 px-4 py-3 text-white placeholder-slate-500 outline-none transition focus:border-purple-500 focus:ring-1 focus:ring-purple-500"
          disabled={isScanning}
        />
      </div>

      <div className="flex flex-col gap-2">
        <label className="text-xs font-medium uppercase tracking-wider text-slate-300">Upload PDF Resume</label>
        <Dropzone3D
          onFileSelected={(file) => setSelectedFile(file)}
          selectedFile={selectedFile}
          isScanning={isScanning}
          disabled={isScanning}
        />
      </div>

      <button
        type="submit"
        disabled={isScanning || !selectedFile || !name.trim() || !email.trim()}
        className="mt-2 w-full rounded-2xl bg-gradient-to-r from-purple-600 to-indigo-600 py-4 font-semibold text-white shadow-[0_0_25px_rgba(147,51,234,0.3)] transition-all hover:scale-[1.01] hover:shadow-[0_0_35px_rgba(147,51,234,0.5)] active:scale-[0.99] disabled:opacity-50 disabled:pointer-events-none"
      >
        {isScanning ? "Evaluating Resume with AI..." : "Submit & Start AI Screening"}
      </button>
    </form>
  );
}
