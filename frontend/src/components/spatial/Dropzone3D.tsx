"use client";

import { useState, useRef, ChangeEvent, DragEvent } from "react";
import { motion, useMotionValue, useTransform, useSpring } from "framer-motion";

interface Dropzone3DProps {
  onFileSelected: (file: File) => void;
  selectedFile: File | null;
  isScanning?: boolean;
  disabled?: boolean;
}

export function Dropzone3D({
  onFileSelected,
  selectedFile,
  isScanning = false,
  disabled = false,
}: Dropzone3DProps) {
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Mouse tracking for 3D isometric tilt
  const mouseX = useMotionValue(0);
  const mouseY = useMotionValue(0);

  const rotateXSmooth = useSpring(useTransform(mouseY, [-0.5, 0.5], [15, -15]), {
    stiffness: 300,
    damping: 20,
  });
  const rotateYSmooth = useSpring(useTransform(mouseX, [-0.5, 0.5], [-15, 15]), {
    stiffness: 300,
    damping: 20,
  });

  const handleMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
    if (disabled) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const width = rect.width;
    const height = rect.height;
    const x = (e.clientX - rect.left) / width - 0.5;
    const y = (e.clientY - rect.top) / height - 0.5;
    mouseX.set(x);
    mouseY.set(y);
  };

  const handleMouseLeave = () => {
    mouseX.set(0);
    mouseY.set(0);
    setIsDragging(false);
  };

  const handleDragOver = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    if (disabled) return;
    setIsDragging(true);
  };

  const handleDragLeave = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    if (disabled) return;

    const files = e.dataTransfer.files;
    if (files && files.length > 0) {
      const file = files[0];
      if (file.type === "application/pdf" || file.name.endsWith(".pdf")) {
        onFileSelected(file);
      }
    }
  };

  const handleInputChange = (e: ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (files && files.length > 0) {
      onFileSelected(files[0]);
    }
  };

  return (
    <div className="perspective-1000 my-4 w-full cursor-pointer">
      <input
        type="file"
        ref={fileInputRef}
        accept="application/pdf"
        onChange={handleInputChange}
        className="hidden"
        disabled={disabled}
      />
      <motion.div
        style={{
          rotateX: rotateXSmooth,
          rotateY: rotateYSmooth,
          transformStyle: "preserve-3d",
        }}
        onMouseMove={handleMouseMove}
        onMouseLeave={handleMouseLeave}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={() => !disabled && fileInputRef.current?.click()}
        whileHover={{ scale: 1.02 }}
        whileTap={{ scale: 0.98 }}
        className={`relative overflow-hidden rounded-2xl border p-10 text-center transition-all duration-300 ${
          isDragging
            ? "border-purple-500 bg-purple-950/30 shadow-[0_0_40px_rgba(168,85,247,0.4)]"
            : selectedFile
            ? "border-emerald-500/50 bg-emerald-950/20 shadow-[0_0_30px_rgba(16,185,129,0.2)]"
            : "border-white/10 bg-slate-900/60 hover:border-purple-500/50 hover:shadow-[0_0_30px_rgba(147,51,234,0.2)]"
        } backdrop-blur-xl`}
      >
        {/* Holographic scanning effect line */}
        {isScanning && (
          <motion.div
            initial={{ y: "-100%" }}
            animate={{ y: "200%" }}
            transition={{
              repeat: Infinity,
              duration: 1.8,
              ease: "easeInOut",
            }}
            className="pointer-events-none absolute inset-x-0 h-1 bg-gradient-to-r from-transparent via-cyan-400 to-transparent shadow-[0_0_15px_#22d3ee]"
          />
        )}

        <div
          style={{ transform: "translateZ(30px)" }}
          className="flex flex-col items-center justify-center gap-4"
        >
          {isScanning ? (
            <div className="flex flex-col items-center gap-3">
              <div className="h-12 w-12 animate-spin rounded-xl border-4 border-purple-500 border-t-transparent shadow-[0_0_20px_#a855f7]" />
              <p className="text-sm font-medium tracking-wide text-purple-300 animate-pulse">
                AI Parsing Resume & Evaluating Match...
              </p>
            </div>
          ) : selectedFile ? (
            <div className="flex flex-col items-center gap-2">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 shadow-[0_0_20px_rgba(16,185,129,0.3)]">
                <svg
                  className="h-7 w-7"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                  strokeWidth="2"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
                  />
                </svg>
              </div>
              <p className="font-semibold text-white">{selectedFile.name}</p>
              <p className="text-xs text-slate-400">
                {(selectedFile.size / 1024).toFixed(1)} KB • Click to change PDF
              </p>
            </div>
          ) : (
            <div className="flex flex-col items-center gap-3">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-purple-500/10 text-purple-400 border border-purple-500/20 shadow-[0_0_15px_rgba(168,85,247,0.2)]">
                <svg
                  className="h-7 w-7"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                  strokeWidth="2"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
                  />
                </svg>
              </div>
              <div>
                <p className="font-medium text-white">
                  Drag & Drop PDF Resume Here
                </p>
                <p className="mt-1 text-xs text-slate-400">
                  Or click to browse from device (PDF format required)
                </p>
              </div>
            </div>
          )}
        </div>
      </motion.div>
    </div>
  );
}
