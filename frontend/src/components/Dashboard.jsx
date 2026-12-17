import {
  ArrowUpRight,
  BookOpen,
  BrainCircuit,
  Database,
  FileText,
  Layers3,
  Scale,
  Sparkles,
} from "lucide-react";

import BrainVisual from "./BrainVisual.jsx";

const suggestions = [
  {
    title: "Explain a concept",
    question: "Explain the key concepts in my knowledge sources.",
    icon: BookOpen,
    tone: "blue",
  },
  {
    title: "Summarize a document",
    question: "Summarize the key points across my knowledge sources.",
    icon: FileText,
    tone: "violet",
  },
  {
    title: "Compare topics",
    question: "Compare the main topics covered in my knowledge sources.",
    icon: Scale,
    tone: "cyan",
  },
  {
    title: "Generate practice questions",
    question: "Generate practice questions from my knowledge sources.",
    icon: BrainCircuit,
    tone: "pink",
  },
];

const chipTones = {
  blue: "hover:border-blue-200 hover:bg-blue-50/80 hover:text-blue-700",
  violet: "hover:border-violet-200 hover:bg-violet-50/80 hover:text-violet-700",
  cyan: "hover:border-cyan-200 hover:bg-cyan-50/80 hover:text-cyan-700",
  pink: "hover:border-pink-200 hover:bg-pink-50/80 hover:text-pink-700",
};

function Stat({ icon: Icon, label, value }) {
  return (
    <div className="flex items-center gap-2.5 rounded-xl border border-slate-200/80 bg-white/95 px-3 py-2">
      <Icon size={15} className="shrink-0 text-brand-500" />
      <span className="text-xs font-medium text-slate-600">{label}</span>
      <span className="ml-auto text-xs font-semibold text-slate-700">{value}</span>
    </div>
  );
}

export default function Dashboard({ stats, vectorStatus, onSuggest, projectName }) {
  const documentCount = stats ? stats.document_count : "—";
  const chunkCount = stats ? stats.chunk_count : "—";
  const databaseLabel =
    vectorStatus === "ready"
      ? "Ready"
      : vectorStatus === "unavailable"
        ? "Unavailable"
        : "Checking";

  return (
    <section aria-label="Knowledge workspace" className="mx-auto w-full max-w-4xl animate-fade-up pb-2">
      <div className="relative isolate overflow-hidden rounded-[2rem] border border-white bg-white/85 px-4 pb-5 pt-4 text-center shadow-[0_16px_48px_rgba(47,64,111,.08)] backdrop-blur-xl sm:px-8 sm:pb-7 sm:pt-5">
        <div
          className="pointer-events-none absolute inset-0 -z-10 opacity-90"
          style={{
            background:
              "radial-gradient(ellipse at 50% 23%, rgba(198,216,255,.28), transparent 36%), radial-gradient(ellipse at 16% 78%, rgba(224,211,255,.2), transparent 33%), radial-gradient(ellipse at 88% 79%, rgba(190,239,250,.18), transparent 34%)",
          }}
          aria-hidden="true"
        />
        <div className="relative mx-auto h-36 w-52 max-w-full sm:h-44 sm:w-64">
          <div className="brain-halo absolute inset-[8%] rounded-full !opacity-75" aria-hidden="true" />
          <BrainVisual className="absolute inset-0 h-full w-full" />
          <span className="absolute bottom-1 left-1/2 grid h-8 w-8 -translate-x-1/2 place-items-center rounded-xl border border-white/90 bg-white/80 text-brand-600 shadow-soft">
            <BrainCircuit size={17} className="animated-brain" />
          </span>
        </div>

        <p className="mt-1 inline-flex items-center gap-1.5 rounded-full border border-white/90 bg-white/70 px-3 py-1 text-[10px] font-semibold uppercase tracking-[0.15em] text-brand-600">
          <Sparkles size={12} /> AI Knowledge Assistant
        </p>
        <h1 className="mt-3 text-2xl font-bold tracking-tight text-[#233454] sm:text-3xl">
          {projectName ? `Ask ${projectName}` : "How can I help you today?"}
        </h1>
        <p className="mx-auto mt-2 max-w-lg text-sm leading-6 text-slate-600">
          Ask questions across your documents and knowledge sources.
        </p>

        <div className="mx-auto mt-5 grid max-w-xl grid-cols-1 gap-2 text-left sm:grid-cols-3">
          <Stat icon={FileText} label="Documents" value={documentCount} />
          <Stat icon={Layers3} label="Chunks" value={chunkCount} />
          <Stat icon={Database} label="Vector index" value={databaseLabel} />
        </div>

        <div className="mt-5">
          <p className="mb-2.5 text-xs font-semibold text-slate-600">Try asking</p>
          <div className="flex flex-wrap justify-center gap-2">
            {suggestions.map(({ title, question, icon: Icon, tone }) => (
              <button
                type="button"
                key={title}
                onClick={() => onSuggest(question)}
                className={`group inline-flex min-h-10 items-center gap-2 rounded-full border border-slate-200 bg-white px-3.5 py-2 text-[13px] font-semibold text-slate-700 shadow-sm transition duration-200 hover:-translate-y-0.5 hover:shadow-soft focus-visible:outline-blue-400 ${chipTones[tone]}`}
              >
                <Icon size={14} className="text-brand-500" />
                {title}
                <ArrowUpRight size={13} className="opacity-50 transition group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:opacity-100" />
              </button>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
