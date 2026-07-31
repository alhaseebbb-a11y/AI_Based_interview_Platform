"use client";

import { useEffect, useState } from "react";
import {
  createJob,
  listJobs,
  listJobCandidates,
  JobResponse,
  CandidateResponse,
} from "@/lib/api/client";
import {
  SpatialJobCard,
  CandidateLeaderboard,
  CandidateMediaModal,
} from "@/components/spatial";
import { getAuthUser, clearAuthSession, AuthUser } from "@/lib/api/auth";

const MOCK_FALLBACK_JOBS: JobResponse[] = [
  {
    id: "11111111-1111-4111-8111-111111111111",
    title: "Senior Full-Stack Engineer",
    description: "Architect async Python FastAPI backend services and spatial Next.js interfaces.",
    match_threshold: 65,
    num_questions: 10,
    created_at: new Date().toISOString(),
    interview_url: "http://localhost:3000/interview/11111111-1111-4111-8111-111111111111",
  },
  {
    id: "22222222-2222-4222-8222-222222222222",
    title: "AI Systems Specialist",
    description: "Deploy LLM structured prompt pipelines and WebRTC real-time media proctoring.",
    match_threshold: 75,
    num_questions: 10,
    created_at: new Date().toISOString(),
    interview_url: "http://localhost:3000/interview/22222222-2222-4222-8222-222222222222",
  },
];

const MOCK_FALLBACK_CANDIDATES: CandidateResponse[] = [
  {
    id: "33333333-3333-4333-8333-333333333333",
    job_id: "11111111-1111-4111-8111-111111111111",
    name: "Alex Rivera",
    email: "alex.rivera@example.com",
    resume_url: null,
    status: "COMPLETED",
    final_score: 0.92,
    media_url: null,
    created_at: new Date().toISOString(),
  },
  {
    id: "44444444-4444-4444-8444-444444444444",
    job_id: "11111111-1111-4111-8111-111111111111",
    name: "Sarah Chen",
    email: "sarah.chen@example.com",
    resume_url: null,
    status: "PASSED",
    final_score: 0.85,
    media_url: null,
    created_at: new Date().toISOString(),
  },
];

export function RecruiterDashboard() {
  const [currentUser, setCurrentUser] = useState<AuthUser | null>(null);
  const [jobs, setJobs] = useState<JobResponse[]>([]);
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const [candidates, setCandidates] = useState<CandidateResponse[]>([]);
  const [selectedCandidate, setSelectedCandidate] = useState<CandidateResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [backendError, setBackendError] = useState<string | null>(null);

  // New Job Modal state
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [threshold, setThreshold] = useState(65);
  const [numQuestions, setNumQuestions] = useState(10);
  const [isSubmittingJob, setIsSubmittingJob] = useState(false);

  useEffect(() => {
    const user = getAuthUser();
    if (user) {
      setCurrentUser(user);
    }

    async function loadDashboardData() {
      try {
        const fetchedJobs = await listJobs();
        setJobs(fetchedJobs);
        if (fetchedJobs.length > 0) {
          setSelectedJobId(fetchedJobs[0].id);
        } else {
          setJobs(MOCK_FALLBACK_JOBS);
          setSelectedJobId(MOCK_FALLBACK_JOBS[0].id);
        }
      } catch (err) {
        console.warn("Backend API offline, using fallback UI preview data", err);
        setBackendError(
          "FastAPI Backend Offline. Please start Uvicorn server at http://localhost:8000."
        );
        setJobs(MOCK_FALLBACK_JOBS);
        setSelectedJobId(MOCK_FALLBACK_JOBS[0].id);
      } finally {
        setIsLoading(false);
      }
    }

    loadDashboardData();
  }, []);

  useEffect(() => {
    async function loadCandidates() {
      if (!selectedJobId) return;
      try {
        const candList = await listJobCandidates(selectedJobId);
        setCandidates(candList);
      } catch {
        setCandidates(MOCK_FALLBACK_CANDIDATES);
      }
    }

    loadCandidates();
  }, [selectedJobId]);

  const handleCreateJob = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !description.trim() || isSubmittingJob) return;

    const validatedQuestions = Math.min(50, Math.max(1, Number(numQuestions) || 10));

    setIsSubmittingJob(true);
    try {
      const newJob = await createJob({
        title,
        description,
        match_threshold: Number(threshold),
        num_questions: validatedQuestions,
      });
      setJobs((prev) => [newJob, ...prev]);
      setSelectedJobId(newJob.id);
      setTitle("");
      setDescription("");
      setThreshold(65);
      setNumQuestions(10);
      setShowCreateModal(false);
    } catch {
      // Fallback local create if backend offline
      const mockJob: JobResponse = {
        id: `job-${Date.now()}`,
        title,
        description,
        match_threshold: Number(threshold),
        num_questions: validatedQuestions,
        created_at: new Date().toISOString(),
        interview_url: `http://localhost:3000/interview/job-${Date.now()}`,
      };
      setJobs((prev) => [mockJob, ...prev]);
      setSelectedJobId(mockJob.id);
      setShowCreateModal(false);
    } finally {
      setIsSubmittingJob(false);
    }
  };


  const selectedJob = jobs.find((j) => j.id === selectedJobId);

  return (
    <div className="flex flex-col gap-10">
      {/* Backend Offline Warning Banner */}
      {backendError && (
        <div className="flex items-center justify-between rounded-2xl border border-amber-500/30 bg-amber-950/40 p-4 text-sm text-amber-300 shadow-lg">
          <div className="flex items-center gap-3">
            <span className="text-xl">⚠️</span>
            <div>
              <p className="font-semibold text-amber-200">Backend Server Unreachable</p>
              <p className="text-xs text-amber-400">
                To connect to live database & LLM API, run in your terminal:{" "}
                <code className="rounded bg-black/40 px-2 py-0.5 font-mono text-white">
                  cd backend; .\.venv\Scripts\python -m uvicorn ai_interview_platform.main:app --reload --app-dir src
                </code>
              </p>
            </div>
          </div>
          <button
            onClick={() => setBackendError(null)}
            className="text-xs text-amber-400 hover:text-white"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Header Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-white/10 pb-6">
        <div>
          <span className="text-xs font-semibold uppercase tracking-[0.35em] text-purple-400">
            Recruiter Command Center
          </span>
          <h1 className="mt-1 text-3xl font-extrabold text-white">
            Campaign & Evaluation Terminal
          </h1>
        </div>

        <div className="flex items-center gap-4">
          <div className="flex items-center gap-3 rounded-2xl border border-white/10 bg-slate-900/80 px-4 py-2 text-xs">
            <span className="flex h-8 w-8 items-center justify-center rounded-full bg-purple-600 font-bold uppercase text-white">
              {currentUser?.name ? currentUser.name.charAt(0) : "R"}
            </span>
            <div className="flex flex-col text-left">
              <span className="font-bold text-white">
                {currentUser?.name || "Lead Recruiter"}
              </span>
              <span className="text-[10px] text-slate-400">
                {currentUser?.email || "recruiter@platform.com"}
              </span>
            </div>
            <button
              onClick={() => {
                clearAuthSession();
                window.location.href = "/login";
              }}
              className="ml-2 rounded-lg bg-rose-500/20 px-2.5 py-1 font-semibold text-rose-300 hover:bg-rose-500/30 transition"
            >
              Logout
            </button>
          </div>

          <button
            onClick={() => setShowCreateModal(true)}
            className="rounded-2xl bg-gradient-to-r from-purple-600 to-indigo-600 px-6 py-3 font-semibold text-white shadow-[0_0_25px_rgba(147,51,234,0.4)] transition hover:scale-[1.02] hover:shadow-[0_0_35px_rgba(147,51,234,0.6)] active:scale-[0.98]"
          >
            + Create New Job Posting
          </button>
        </div>
      </div>


      {/* Active Jobs Grid */}
      <section className="flex flex-col gap-4">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
          Active Job Campaigns ({jobs.length})
        </h2>

        {isLoading ? (
          <div className="rounded-3xl border border-white/10 bg-slate-900/40 p-12 text-center text-slate-400">
            Loading active campaigns...
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
            {jobs.map((job) => (
              <SpatialJobCard
                key={job.id}
                job={job}
                candidateCount={job.id === selectedJobId ? candidates.length : 0}
                isSelected={job.id === selectedJobId}
                onSelectJob={(id) => setSelectedJobId(id)}
              />
            ))}
          </div>
        )}
      </section>

      {/* Candidate Leaderboard Section */}
      {selectedJob && (
        <section className="flex flex-col gap-6 rounded-3xl border border-white/10 bg-slate-900/60 p-8 shadow-2xl backdrop-blur-xl">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-white/10 pb-4">
            <div>
              <span className="text-xs font-semibold uppercase tracking-wider text-purple-400">
                Candidate Leaderboard & Rankings
              </span>
              <h2 className="text-2xl font-bold text-white">{selectedJob.title}</h2>
            </div>
            <span className="text-xs text-slate-400">
              Min Threshold: <strong className="text-purple-400">{selectedJob.match_threshold}%</strong>
            </span>
          </div>

          <CandidateLeaderboard
            candidates={candidates}
            onSelectCandidate={(c) => setSelectedCandidate(c)}
          />
        </section>
      )}

      {/* Candidate Video Playback & Evaluation Modal */}
      {selectedCandidate && (
        <CandidateMediaModal
          candidate={selectedCandidate}
          onClose={() => setSelectedCandidate(null)}
        />
      )}

      {/* Create Job Posting Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-6 backdrop-blur-md">
          <form
            onSubmit={handleCreateJob}
            className="relative max-w-lg w-full rounded-3xl border border-purple-500/30 bg-slate-900/95 p-8 shadow-2xl flex flex-col gap-6"
          >
            <button
              type="button"
              onClick={() => setShowCreateModal(false)}
              className="absolute top-6 right-6 flex h-8 w-8 items-center justify-center rounded-full bg-slate-950 text-slate-400 hover:text-white"
            >
              ✕
            </button>

            <div>
              <h3 className="text-2xl font-bold text-white">Create New Job Posting</h3>
              <p className="mt-1 text-xs text-slate-400">
                Set role context and minimum resume match threshold for AI screening.
              </p>
            </div>

            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium uppercase tracking-wider text-slate-300">
                Job Title
              </label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Senior Python Developer"
                className="rounded-xl border border-white/10 bg-slate-950/60 px-4 py-3 text-white placeholder-slate-500 outline-none focus:border-purple-500"
                required
              />
            </div>

            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium uppercase tracking-wider text-slate-300">
                Job Description & Technical Requirements
              </label>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                rows={4}
                placeholder="Describe key responsibilities, required skills, and technologies..."
                className="w-full rounded-xl border border-white/10 bg-slate-950/60 p-4 text-white placeholder-slate-500 outline-none focus:border-purple-500"
                required
              />
            </div>

            <div className="flex flex-col gap-2">
              <div className="flex items-center justify-between text-xs text-slate-300">
                <label className="font-medium uppercase tracking-wider">
                  Minimum Resume Match Threshold
                </label>
                <span className="font-bold text-purple-400">{threshold}%</span>
              </div>
              <input
                type="range"
                min="0"
                max="100"
                value={threshold}
                onChange={(e) => setThreshold(Number(e.target.value))}
                className="accent-purple-500 cursor-pointer"
              />
            </div>

            <div className="flex flex-col gap-2">
              <div className="flex items-center justify-between text-xs text-slate-300">
                <label className="font-medium uppercase tracking-wider">
                  Number of Interview Questions
                </label>
                <span className="font-bold text-indigo-400">{numQuestions} questions</span>
              </div>
              <input
                type="number"
                min="1"
                max="50"
                value={numQuestions}
                onChange={(e) => {
                  const val = parseInt(e.target.value, 10);
                  if (!isNaN(val)) {
                    setNumQuestions(Math.min(50, Math.max(1, val)));
                  } else {
                    setNumQuestions(10);
                  }
                }}
                placeholder="Number of questions (1 - 50)"
                className="rounded-xl border border-white/10 bg-slate-950/60 px-4 py-3 text-white placeholder-slate-500 outline-none focus:border-purple-500"
                required
              />
              <p className="text-[11px] text-slate-400">
                Candidates will be presented with exactly this number of questions during their interview (Allowed: 1–50).
              </p>
            </div>


            <button
              type="submit"
              disabled={isSubmittingJob || !title.trim() || !description.trim()}
              className="mt-2 w-full rounded-2xl bg-gradient-to-r from-purple-600 to-indigo-600 py-4 font-semibold text-white shadow-[0_0_25px_rgba(147,51,234,0.4)] transition hover:scale-[1.01] active:scale-[0.99] disabled:opacity-50"
            >
              {isSubmittingJob ? "Saving Job Posting..." : "Publish Job Campaign"}
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
