import { useEffect, useState } from "react";
import { BrainCircuit, LoaderCircle } from "lucide-react";

export default function ThinkingIndicator({
  compact = false,
  videoSrc = "/assets/ai-thinking.mp4",
  title = "AI is thinking…",
  detail = "Analyzing your knowledge…",
}) {
  const [reducedMotion, setReducedMotion] = useState(() =>
    window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  );
  const [videoReady, setVideoReady] = useState(false);
  const [videoFailed, setVideoFailed] = useState(false);

  useEffect(() => {
    const preference = window.matchMedia("(prefers-reduced-motion: reduce)");
    const updatePreference = () => setReducedMotion(preference.matches);
    preference.addEventListener("change", updatePreference);
    return () => preference.removeEventListener("change", updatePreference);
  }, []);

  const videoClassName = compact
    ? "h-12 w-20"
    : "h-16 w-28";
  const fallbackClassName = compact
    ? "h-12 w-20"
    : "h-16 w-28";

  return (
    <div
      role="status"
      aria-live="polite"
      className={`flex items-center gap-3 text-slate-600 ${
        compact
          ? "rounded-xl border border-blue-100 bg-white/90 p-2.5 text-xs shadow-sm"
          : "px-2 py-2 text-sm"
      }`}
    >
      {!reducedMotion && !videoFailed ? (
        <span
          aria-hidden="true"
          className={`${videoClassName} relative grid shrink-0 place-items-center overflow-hidden rounded-xl bg-slate-950 shadow-sm`}
        >
          <video
            autoPlay
            muted
            loop
            playsInline
            preload="auto"
            onLoadedData={() => setVideoReady(true)}
            onError={() => setVideoFailed(true)}
            className="absolute inset-0 h-full w-full object-cover"
          >
            <source src={videoSrc} type="video/mp4" />
          </video>
          {!videoReady && (
            <LoaderCircle size={18} className="relative z-10 animate-spin text-white" />
          )}
        </span>
      ) : (
        <span
          aria-hidden="true"
          className={`${fallbackClassName} grid shrink-0 place-items-center rounded-xl bg-gradient-to-br from-blue-50 to-violet-100 text-brand-600`}
        >
          {reducedMotion ? (
            <BrainCircuit size={compact ? 20 : 24} />
          ) : (
            <LoaderCircle size={compact ? 18 : 20} className="animate-spin" />
          )}
        </span>
      )}
      <span className="min-w-0">
        <span className="block font-semibold text-[#293956]">{title}</span>
        <span className="mt-0.5 block text-slate-500">{detail}</span>
      </span>
    </div>
  );
}
