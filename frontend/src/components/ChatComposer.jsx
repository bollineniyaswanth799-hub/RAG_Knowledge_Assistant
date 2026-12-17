import { ArrowUp, Globe2, LoaderCircle, MessageSquareText } from "lucide-react";
import { useRef } from "react";

export default function ChatComposer({
  value,
  onChange,
  onSubmit,
  disabled,
  enterToSend = true,
  webSearchEnabled = false,
  onWebSearchChange,
  webSearchConfigured = false,
}) {
  const inputRef = useRef(null);

  function submit() {
    if (disabled || !value.trim()) return;
    onSubmit(value.trim());
    onChange("");
  }

  function handleKeyDown(event) {
    if (
      enterToSend &&
      event.key === "Enter" &&
      !event.shiftKey &&
      !event.nativeEvent.isComposing
    ) {
      event.preventDefault();
      submit();
    }
  }

  return (
    <footer className="chat-composer z-20 shrink-0 border-t border-slate-200 bg-white/95 px-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] pt-3 backdrop-blur-xl sm:px-5 lg:px-7">
      <form
        onSubmit={(event) => {
          event.preventDefault();
          submit();
        }}
        className="chat-composer-form mx-auto flex max-w-[1120px] items-end gap-2 rounded-2xl border border-slate-300 bg-white p-2 shadow-[0_8px_24px_rgba(47,64,111,.1)] focus-within:border-blue-400 focus-within:ring-4 focus-within:ring-blue-100/70"
      >
        <span className="mb-1.5 ml-1 hidden shrink-0 text-muted sm:block" aria-hidden="true">
          <MessageSquareText size={19} />
        </span>
        <label className="sr-only" htmlFor="knowledge-question">
          Ask a question about your knowledge sources
        </label>
        <textarea
          id="knowledge-question"
          ref={inputRef}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask a question about your knowledge sources..."
          rows={1}
          disabled={disabled}
          className="max-h-36 min-h-11 flex-1 resize-y border-0 bg-transparent px-2 py-2.5 text-sm leading-5 text-ink outline-none placeholder:text-muted focus:ring-0 disabled:cursor-not-allowed disabled:opacity-60"
        />
        <button
          type="submit"
          disabled={disabled || !value.trim()}
          aria-label={disabled ? "Generating answer" : "Send message"}
          className="chat-composer-send grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-500 text-white shadow-sm transition hover:bg-brand-600 disabled:cursor-not-allowed disabled:bg-slate-300"
        >
          {disabled ? (
            <LoaderCircle size={19} className="animate-spin" />
          ) : (
            <ArrowUp size={21} strokeWidth={2.5} />
          )}
        </button>
      </form>
      <p className="mx-auto mt-1.5 hidden max-w-[1120px] text-[11px] font-medium text-slate-600 sm:block">
        {enterToSend
          ? "Enter to send · Shift + Enter for a new line"
          : "Enter for a new line · Use the send button to submit"}
      </p>
      <div className="mx-auto mt-2 flex max-w-[1120px] flex-wrap items-center gap-x-2 gap-y-1">
        <label
          className={`inline-flex items-center gap-2 text-xs font-semibold ${
            webSearchConfigured ? "cursor-pointer text-slate-700" : "cursor-not-allowed text-slate-500"
          }`}
        >
          <input
            type="checkbox"
            checked={webSearchEnabled}
            onChange={(event) => onWebSearchChange?.(event.target.checked)}
            disabled={!webSearchConfigured || disabled}
            className="h-4 w-4 rounded border-slate-300 accent-brand-600"
          />
          <Globe2 size={15} className={webSearchEnabled ? "text-brand-600" : "text-slate-500"} />
          Search the Web
        </label>
        {!webSearchConfigured && (
          <span className="text-[11px] text-slate-500">
            Configure TAVILY_API_KEY in the backend .env and restart the backend to enable.
          </span>
        )}
      </div>
    </footer>
  );
}
