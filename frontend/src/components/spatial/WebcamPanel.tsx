"use client";

import { useEffect, useRef, useState } from "react";

interface WebcamPanelProps {
  candidateId: string;
}

export function WebcamPanel({ candidateId }: WebcamPanelProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [streamActive, setStreamActive] = useState(false);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  useEffect(() => {
    async function initWebcam() {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: true,
          audio: true,
        });
        streamRef.current = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
        }
        setStreamActive(true);

        // MediaRecorder capturing chunks every 5000ms
        const mimeType = MediaRecorder.isTypeSupported("video/webm")
          ? "video/webm"
          : "video/mp4";
        const recorder = new MediaRecorder(stream, { mimeType });
        mediaRecorderRef.current = recorder;

        recorder.ondataavailable = async (event: BlobEvent) => {
          if (event.data && event.data.size > 0) {
            const formData = new FormData();
            formData.append("file", event.data, `chunk_${Date.now()}.webm`);

            try {
              const API_BASE_URL =
                process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";
              await fetch(
                `${API_BASE_URL}/sessions/${candidateId}/media-chunk`,
                {
                  method: "POST",
                  body: formData,
                }
              );
            } catch (err) {
              console.error("Failed to upload media chunk", err);
            }
          }
        };

        recorder.start(5000); // 5000ms chunks
      } catch (err) {
        console.error("Camera/Mic access denied or unavailable", err);
      }
    }

    if (candidateId) {
      initWebcam();
    }

    return () => {
      if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
        try {
          mediaRecorderRef.current.stop();
        } catch {
          // ignore
        }
      }
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
      }
      if (videoRef.current) {
        videoRef.current.srcObject = null;
      }
    };
  }, [candidateId]);

  return (
    <div className="fixed top-6 right-6 z-40 w-64 overflow-hidden rounded-2xl border border-white/20 bg-slate-950/80 p-2 shadow-2xl backdrop-blur-xl">
      <div className="relative aspect-video w-full overflow-hidden rounded-xl bg-slate-900">
        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          className="h-full w-full object-cover"
        />
        {!streamActive && (
          <div className="absolute inset-0 flex items-center justify-center text-xs text-slate-400">
            Requesting Camera...
          </div>
        )}
        <div className="absolute top-2 left-2 flex items-center gap-1.5 rounded-full bg-slate-900/80 px-2.5 py-1 text-[10px] font-semibold text-emerald-400 border border-emerald-500/30">
          <span className="h-2 w-2 animate-ping rounded-full bg-emerald-400" />
          REC • Live Stream
        </div>
      </div>
    </div>
  );
}
