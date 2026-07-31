import { CandidateInterviewLanding } from "./CandidateInterviewLanding";

type InterviewPageProps = {
  params: Promise<{ jobId: string }>;
};

export default async function InterviewPage({ params }: InterviewPageProps) {
  const { jobId } = await params;

  return (
    <main className="mx-auto flex min-h-screen max-w-5xl flex-col gap-8 px-6 py-12">
      <header className="flex flex-col gap-2">
        <span className="text-xs font-semibold uppercase tracking-[0.35em] text-purple-400">
          AI Candidate Interview Portal
        </span>
        <h1 className="text-3xl font-bold tracking-tight text-white">
          Technical Screening Stage
        </h1>
      </header>

      <CandidateInterviewLanding jobId={jobId} />
    </main>
  );
}
