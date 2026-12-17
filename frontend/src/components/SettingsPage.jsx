import { AlertTriangle, BrainCircuit, Moon, Trash2, Zap } from "lucide-react";

function PreferenceToggle({ id, title, description, checked, onChange }) {
  return (
    <label htmlFor={id} className="flex cursor-pointer items-center justify-between gap-4 py-4">
      <span>
        <span className="block text-sm font-medium text-ink">{title}</span>
        <span className="mt-1 block text-xs leading-5 text-muted">{description}</span>
      </span>
      <input
        id={id}
        type="checkbox"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
        className="h-4 w-4 shrink-0 accent-brand-500"
      />
    </label>
  );
}

export default function SettingsPage({
  introEnabled,
  onIntroChange,
  enterToSend,
  onEnterToSendChange,
  theme,
  onThemeChange,
  onDeleteAllChats,
  geminiStatus,
  vectorStatus,
  imageStatus,
}) {
  return (
    <section className="mx-auto w-full max-w-4xl animate-fade-up space-y-5 px-4 py-6 sm:px-7">
      <header>
        <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.15em] text-brand-600">
          <Zap size={14} /> Workspace preferences
        </p>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight text-navy-900 sm:text-3xl">Settings</h1>
        <p className="mt-1.5 text-sm text-muted">Personalize your workspace and manage conversation data.</p>
      </header>

      <section className="rounded-2xl border border-line bg-white px-4 shadow-soft sm:px-5">
        <div className="border-b border-line py-4">
          <h2 className="text-sm font-semibold text-navy-900">Appearance</h2>
          <div className="mt-3 flex items-center justify-between gap-4">
            <span className="flex items-center gap-2 text-sm text-ink">
              <Moon size={16} className="text-muted" /> Theme
            </span>
            <select
              aria-label="Theme preference"
              value={theme}
              onChange={(event) => onThemeChange(event.target.value)}
              className="rounded-xl border border-line bg-white px-3 py-2 text-sm text-ink"
            >
              <option value="system">System</option>
              <option value="light">Light</option>
              <option value="dark">Dark</option>
            </select>
          </div>
        </div>
        <div className="border-b border-line">
          <h2 className="pt-4 text-sm font-semibold text-navy-900">Experience</h2>
          <PreferenceToggle
            id="intro-enabled"
            title="Opening animation"
            description="Show the animated AI welcome when this workspace is opened."
            checked={introEnabled}
            onChange={onIntroChange}
          />
          <div className="border-t border-line">
            <PreferenceToggle
              id="enter-to-send"
              title="Enter to send"
              description="Use Enter to send a message; Shift + Enter always creates a new line."
              checked={enterToSend}
              onChange={onEnterToSendChange}
            />
          </div>
        </div>
        <div className="py-4">
          <h2 className="text-sm font-semibold text-navy-900">Conversation data</h2>
          <p className="mt-1 text-xs leading-5 text-muted">
            Deleting chats removes saved messages and their project conversation links. Projects, indexed sources, and ChromaDB data are kept.
          </p>
          <button
            type="button"
            onClick={onDeleteAllChats}
            className="mt-3 inline-flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm font-semibold text-rose-700 transition hover:bg-rose-100"
          >
            <Trash2 size={15} /> Delete all chats
          </button>
        </div>
      </section>

      <section className="rounded-2xl border border-line bg-white p-4 shadow-soft sm:p-5">
        <div className="flex items-center gap-3">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-blue-50 text-brand-500">
            <BrainCircuit size={22} />
          </span>
          <div>
            <h2 className="text-sm font-semibold text-navy-900">AI Knowledge Assistant</h2>
            <p className="text-xs text-muted">Your Intelligent Knowledge Workspace</p>
          </div>
        </div>
        <div className="mt-4 grid gap-2 text-xs sm:grid-cols-3">
          <p className="rounded-lg bg-slate-50 px-3 py-2.5 text-muted">
            Gemini: <span className="font-semibold text-ink">{geminiStatus || "Checking"}</span>
          </p>
          <p className="rounded-lg bg-slate-50 px-3 py-2.5 text-muted">
            Vector database: <span className="font-semibold text-ink">{vectorStatus || "Checking"}</span>
          </p>
          <p className="rounded-lg bg-slate-50 px-3 py-2.5 text-muted">
            Image generation: <span className="font-semibold text-ink">{imageStatus?.configured ? "Configured" : "Not configured"}</span>
          </p>
        </div>
        {!imageStatus?.configured && (
          <p className="mt-3 flex items-start gap-2 text-[11px] leading-5 text-muted">
            <AlertTriangle size={14} className="mt-0.5 shrink-0 text-amber-500" />
            Image Studio currently requires a real backend image-generation provider; no images are simulated.
          </p>
        )}
      </section>
    </section>
  );
}
