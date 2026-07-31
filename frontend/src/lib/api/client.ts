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

// ----------------------------------------------------
// CANDIDATE MOCK INTERVIEW API MODULE
// ----------------------------------------------------

export interface MockQuestion {
  id: string;
  question_number: number;
  question_text: string;
  candidate_answer?: string | null;
  expected_answer?: string | null;
  ai_score?: number | null;
  ai_feedback?: string | null;
}

export interface MockInterview {
  id: string;
  candidate_id: string;
  job_role: string;
  question_count: number;
  status: string;
  final_score?: number | null;
  strengths?: string | null;
  areas_to_improve?: string | null;
  recommended_prep?: string | null;
  overall_performance?: string | null;
  created_at: string;
  completed_at?: string | null;
  questions?: MockQuestion[];
  feedback?: FeedbackResponse | null;
}

export async function createMockInterview(
  jobRole: string,
  questionCount: number,
  resumeFile?: File | null
): Promise<MockInterview> {
  const formData = new FormData();
  formData.append("job_role", jobRole);
  formData.append("question_count", questionCount.toString());
  if (resumeFile) {
    formData.append("file", resumeFile);
  }

  const response = await safeFetch(`${API_BASE_URL}/candidate/mock-interviews`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    throw new Error(errData.detail || "Failed to create mock interview.");
  }

  return response.json();
}

export async function generateMockQuestions(mockId: string): Promise<MockQuestion[]> {
  const response = await safeFetch(`${API_BASE_URL}/candidate/mock-interviews/${mockId}/generate`, {
    method: "POST",
  });

  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    throw new Error(errData.detail || "Failed to generate mock questions.");
  }

  return response.json();
}

export async function listCandidateMockInterviews(): Promise<MockInterview[]> {
  const response = await safeFetch(`${API_BASE_URL}/candidate/mock-interviews`, {
    cache: "no-store",
  });

  if (!response.ok) {
    return [];
  }

  return response.json();
}

export async function getMockInterviewDetail(mockId: string): Promise<MockInterview> {
  const response = await safeFetch(`${API_BASE_URL}/candidate/mock-interviews/${mockId}`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error("Failed to load mock interview detail.");
  }

  return response.json();
}

export async function submitMockQuestionAnswer(
  mockId: string,
  questionId: string,
  answerText: string
): Promise<MockQuestion> {
  const response = await safeFetch(
    `${API_BASE_URL}/candidate/mock-interviews/${mockId}/questions/${questionId}/answer`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answer_text: answerText }),
    }
  );

  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    throw new Error(errData.detail || "Failed to submit answer.");
  }

  return response.json();
}

export async function completeMockInterview(mockId: string): Promise<MockInterview> {
  const response = await safeFetch(`${API_BASE_URL}/candidate/mock-interviews/${mockId}/complete`, {
    method: "POST",
  });

  if (!response.ok) {
    throw new Error("Failed to finalize mock interview evaluation.");
  }

  return response.json();
}

export async function submitMockFeedback(
  mockId: string,
  rating: number,
  comment?: string
): Promise<FeedbackResponse> {
  const response = await safeFetch(`${API_BASE_URL}/candidate/mock-interviews/${mockId}/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ rating, comment }),
  });

  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    throw new Error(errData.detail || "Failed to submit feedback.");
  }

  return response.json();
}
