import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowRight, BrainCircuit } from "lucide-react";

import BrainVisual from "./BrainVisual.jsx";

const INTRO_DURATION_MS = 4400;

export default function IntroScreen({ onSkip }) {
  const [exiting, setExiting] = useState(false);
  const [videoFailed, setVideoFailed] = useState(false);
  const [videoReady, setVideoReady] = useState(false);
  const videoRef = useRef(null);
  const finish = useCallback(() => {
    if (exiting) return;
    setExiting(true);
    window.setTimeout(onSkip, 420);
  }, [exiting, onSkip]);

  useEffect(() => {
    const timer = window.setTimeout(finish, INTRO_DURATION_MS);
    return () => window.clearTimeout(timer);
  }, [finish]);

  useEffect(() => {
    const playback = videoRef.current?.play();
    playback?.catch(() => setVideoFailed(true));
  }, []);

  return (
    <section
      aria-label="AI Knowledge Assistant introduction"
      className={`intro-screen fixed inset-0 z-[100] grid min-h-[100dvh] place-items-center overflow-hidden bg-gradient-to-br from-[#eef5ff] via-[#f5f0ff] to-[#e9f3ff] text-[#182849] ${exiting ? "intro-screen--exiting" : ""}`}
    >
      {!videoFailed && (
        <video
          ref={videoRef}
          className={`intro-video absolute inset-0 h-full w-full object-cover transition-opacity duration-700 ${videoReady ? "opacity-60" : "opacity-0"}`}
          src="/assets/ai-opening.mp4"
          autoPlay
          muted
          loop
          playsInline
          preload="auto"
          aria-hidden="true"
          tabIndex={-1}
          onPlaying={() => setVideoReady(true)}
          onError={() => setVideoFailed(true)}
        />
      )}
      <div className="intro-video-tint pointer-events-none absolute inset-0" aria-hidden="true" />
      <div className="intro-aurora pointer-events-none absolute inset-0" aria-hidden="true" />
      <div className="relative flex w-full max-w-3xl flex-col items-center px-5 text-center">
        <div className="relative h-[min(60vh,520px)] w-full max-w-[620px]">
          <div className="brain-halo absolute inset-[12%] rounded-full" aria-hidden="true" />
          <BrainVisual className="absolute inset-0 h-full w-full" />
          <div className="brain-orbit brain-orbit-one" aria-hidden="true" />
          <div className="brain-orbit brain-orbit-two" aria-hidden="true" />
          <span className="intro-mark absolute bottom-[11%] left-1/2 grid h-12 w-12 -translate-x-1/2 place-items-center rounded-2xl border border-white/80 bg-white/70 text-brand-600 shadow-[0_8px_30px_rgba(77,114,200,.22)] backdrop-blur">
            <BrainCircuit size={25} strokeWidth={1.6} />
          </span>
        </div>
        <p className="intro-kicker text-[10px] font-semibold uppercase tracking-[0.32em] text-brand-600 sm:text-xs">
          Knowledge, connected
        </p>
        <h1 className="intro-title mt-3 text-3xl font-semibold tracking-[-0.04em] text-[#1a2a4b] sm:text-5xl">
          AI Knowledge Assistant
        </h1>
        <p className="mt-3 text-sm font-medium tracking-wide text-[#475569] sm:text-base">
          Your Intelligent Knowledge Workspace
        </p>
        <div className="intro-progress mt-7 h-px w-44 overflow-hidden bg-white/60">
          <span className="block h-full w-full origin-left bg-gradient-to-r from-blue-400 via-cyan-300 to-blue-400" />
        </div>
      </div>
      <button
        type="button"
        onClick={finish}
        className="absolute bottom-6 right-6 inline-flex items-center gap-2 rounded-full border border-white/80 bg-white/65 px-4 py-2 text-xs font-medium text-slate-700 shadow-soft backdrop-blur transition hover:border-blue-200 hover:bg-white hover:text-brand-600"
      >
        Skip intro <ArrowRight size={14} />
      </button>
    </section>
  );
}
