import { BrainCircuit, Menu, UserRound } from "lucide-react";

function GeminiBadge({ status }) {
  const content = {
    verified: { label: "Gemini connected", color: "bg-emerald-400" },
    configured: { label: "Gemini key configured", color: "bg-amber-400" },
    request_failed: { label: "Gemini request failed", color: "bg-rose-400" },
    needs_setup: { label: "Gemini setup required", color: "bg-amber-400" },
  }[status] || { label: "Checking Gemini", color: "bg-slate-400" };

  return (
    <span className="inline-flex items-center gap-2 whitespace-nowrap text-xs font-semibold text-slate-700 sm:text-sm">
      <span className={`h-2 w-2 rounded-full ${content.color}`} aria-hidden="true" />
      {content.label}
    </span>
  );
}

export default function Header({
  geminiStatus,
  onOpenSidebar,
}) {
  return (
    <header className="sticky top-0 z-30 flex h-[66px] shrink-0 items-center gap-3 border-b border-slate-200 bg-white/95 px-3 text-slate-800 shadow-[0_6px_20px_rgba(47,64,111,.06)] backdrop-blur-xl sm:px-5 lg:px-7">
      <button
        type="button"
        className="grid h-9 w-9 shrink-0 place-items-center rounded-xl text-slate-600 transition hover:bg-blue-50 hover:text-brand-600"
        aria-label="Toggle sidebar"
        onClick={onOpenSidebar}
      >
        <Menu size={20} className="transition-transform duration-300 hover:rotate-90" />
      </button>
      <div className="flex min-w-0 items-center gap-2.5">
        <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl border border-white/80 bg-gradient-to-br from-blue-50 via-violet-50 to-cyan-50 text-brand-600 shadow-sm">
          <BrainCircuit size={25} strokeWidth={1.8} className="animated-brain" />
        </span>
        <strong className="truncate text-xs font-semibold tracking-tight text-[#233454] sm:text-base">
          AI Knowledge Assistant
        </strong>
      </div>
      <span className="hidden h-6 w-px bg-slate-200 md:block" aria-hidden="true" />
      <p className="hidden truncate text-sm font-medium text-slate-600 md:block">
        Your Intelligent Knowledge Workspace
      </p>
      <div className="ml-auto flex items-center gap-2.5 sm:gap-4">
        <GeminiBadge status={geminiStatus} />
        <span className="grid h-8 w-8 place-items-center rounded-full border border-white/80 bg-white/75 text-slate-600 shadow-sm">
          <UserRound size={17} aria-label="Profile" />
        </span>
      </div>
    </header>
  );
}
