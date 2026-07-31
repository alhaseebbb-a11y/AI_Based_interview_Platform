import { getAuthToken } from "./auth";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";

export const BACKEND_BASE_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://localhost:8000";

export interface JobResponse {
  id: string;
  title: string;
  description: string;
  match_threshold: number;
  num_questions: number;
  created_at: string;
  interview_url: string;
}

export interface FeedbackResponse {
  id: string;
  candidate_id: string;
  rating: number;
  comment: string | null;
  created_at: string;
}

export interface CandidateResponse {
  id: string;
  job_id: string;
  name: string;
  email: string;
  resume_url: string | null;
  status: "PENDING" | "REJECTED" | "PASSED" | "DISQUALIFIED" | "COMPLETED";
  final_score: number | null;
  media_url: string | null;
  created_at: string;
  feedback?: FeedbackResponse | null;
}

async function safeFetch(url: string, options?: RequestInit): Promise<Response> {
  // Auto-inject JWT token from localStorage if available
  const token = getAuthToken();
  const headers: Record<string, string> = {
    ...(options?.headers as Record<string, string>),
  };
  if (token && !headers["Authorization"]) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  try {
    return await fetch(url, { ...options, headers });
  } catch (err) {
    if (err instanceof TypeError || (err as Error)?.name === "TypeError") {
      throw new Error(
        "Backend API server is unreachable. Please ensure FastAPI is running on http://localhost:8000."
      );
    }
    throw err;
  }
}

export async function fetchHealth(): Promise<{ status: string }> {
  const response = await safeFetch(`${API_BASE_URL}/health`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error("Backend health check failed.");
  }

  return response.json();
}

export async function createJob(payload: {
  title: string;
  description: string;
  match_threshold: number;
  num_questions?: number;
}): Promise<JobResponse> {

  const response = await safeFetch(`${API_BASE_URL}/jobs`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error((err as { detail?: string }).detail || "Failed to create job.");
  }

  return response.json();
}

export async function listJobs(): Promise<JobResponse[]> {
  const response = await safeFetch(`${API_BASE_URL}/jobs`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error("Failed to list jobs.");
  }

  return response.json();
}

export async function getJobById(jobId: string): Promise<JobResponse> {
  const response = await safeFetch(`${API_BASE_URL}/jobs/${jobId}`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error("Failed to fetch job details.");
  }

  return response.json();
}

export async function listJobCandidates(
  jobId: string
): Promise<CandidateResponse[]> {
  const response = await safeFetch(`${API_BASE_URL}/jobs/${jobId}/candidates`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error("Failed to list job candidates.");
  }

  return response.json();
}

export interface CandidateApplyResult {
  candidate_id: string;
  status: "PENDING" | "REJECTED" | "PASSED" | "DISQUALIFIED" | "COMPLETED";
  match_score: number;
  reason: string;
  questions: string[];
}

export async function applyCandidate(
  jobId: string,
  name: string,
  email: string,
  file: File
): Promise<CandidateApplyResult> {
  const formData = new FormData();
  formData.append("job_id", jobId);
  formData.append("name", name);
  formData.append("email", email);
  formData.append("file", file);

  const response = await safeFetch(`${API_BASE_URL}/candidates/apply`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok && response.status !== 406) {
    const errData = await response.json().catch(() => ({}));
    throw new Error(
      (errData as { detail?: string }).detail || "Candidate application failed."
    );
  }

  return response.json();
}

/** Resolve a potentially relative media_url to a full absolute URL pointing at the backend. */
export function resolveMediaUrl(mediaUrl: string | null | undefined): string | null {
  if (!mediaUrl) return null;
  if (mediaUrl.startsWith("http://") || mediaUrl.startsWith("https://")) {
    return mediaUrl;
  }
  // Relative path → prefix with backend base URL
  return `${BACKEND_BASE_URL}/${mediaUrl.replace(/^\/+/, "")}`;
}

export async function submitInterviewFeedback(
  candidateId: string,
  rating: number,
  comment?: string
): Promise<FeedbackResponse> {
  const response = await safeFetch(`${API_BASE_URL}/sessions/${candidateId}/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ rating, comment }),
  });

  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    throw new Error(
      (errData as { detail?: string }).detail || "Failed to submit candidate feedback."
    );
  }

  return response.json();
}

export async function getInterviewFeedback(
  candidateId: string
): Promise<FeedbackResponse | null> {
  const response = await safeFetch(`${API_BASE_URL}/sessions/${candidateId}/feedback`, {
    cache: "no-store",
  });

  if (!response.ok) {
    return null;
  }

  return response.json();
}
