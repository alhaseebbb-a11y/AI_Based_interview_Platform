"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { RecruiterDashboard } from "./RecruiterDashboard";
import { getAuthUser } from "@/lib/api/auth";

export default function RecruiterPage() {
  const router = useRouter();
  const [isAuthorized, setIsAuthorized] = useState(false);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    const user = getAuthUser();
    if (!user) {
      router.replace("/login");
      return;
    }
    if (user.role !== "RECRUITER") {
      // Candidates shouldn't see the recruiter dashboard
      router.replace("/interview/demo");
      return;
    }
    setIsAuthorized(true);
    setChecking(false);
  }, [router]);

  if (checking) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-950">
        <div className="flex flex-col items-center gap-4">
          <div className="h-10 w-10 animate-spin rounded-full border-4 border-purple-500 border-t-transparent" />
          <p className="text-sm text-slate-400">Verifying session...</p>
        </div>
      </div>
    );
  }

  if (!isAuthorized) return null;

  return (
    <main className="mx-auto min-h-screen max-w-6xl px-6 py-12">
      <RecruiterDashboard />
    </main>
  );
}
