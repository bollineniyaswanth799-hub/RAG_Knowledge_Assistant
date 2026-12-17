import { useEffect, useRef, useState } from "react";
import {
  ArrowUp,
  BrainCircuit,
  Globe2,
  LoaderCircle,
  MessageCircle,
  RotateCcw,
  X,
} from "lucide-react";

import { api } from "../api/client.js";
import ThinkingIndicator from "./ThinkingIndicator.jsx";

const STORAGE_KEY = "rag-knowledge-assistant-floating-chat";
const ANSWER_ORIGIN_LABELS = {
  uploaded_knowledge: "Based on your uploaded knowledge",
  web_search: "Based on web search",
  mixed: "Based on documents and web search",
  general_knowledge: "Gemini general knowledge",
  uncertain: "Answer may be uncertain",
};

function readConversationId() {
  try {
    return window.sessionStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

export default function FloatingAssistant({
  selectedSourceIds,
  enterToSend,
  webSearchConfigured = false,
  onNotice,
  onConversationSaved,
}) {
  const [isOpen, setIsOpen] = useState(false);
  const [conversationId, setConversationId] = useState(readConversationId);
  const [messages, setMessages] = useState([]);
  const [value, setValue] = useState("");
  const [webSearchEnabled, setWebSearchEnabled] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const endRef = useRef(null);
  const historyRequested = useRef(false);

  useEffect(() => {
    if (!isOpen || !conversationId || historyRequested.current) return;
    historyRequested.current = true;
    setLoadingHistory(true);
    api.getConversation(conversationId)
      .then((conversation) => setMessages(conversation.messages || []))
      .catch((loadError) => setError(`Could not load this assistant conversation: ${loadError.message}`))
      .finally(() => setLoadingHistory(false));
  }, [conversationId, isOpen]);

  useEffect(() => {
    if (!isOpen) return;
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [isOpen, messages, sending]);

  async function sendMessage(question) {
    const text = question.trim();
    if (!text || sending) return;
    historyRequested.current = true;
    const userMessage = { role: "user", content: text };
    setMessages((current) => [...current, userMessage]);
    setValue("");
    setSending(true);
    setError("");
    try {
      const result = await api.chat(
        text,
        conversationId,
        selectedSourceIds,
        null,
        false,
        webSearchEnabled,
      );
      setConversationId(result.conversation_id);
      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content: result.answer,
          citations: result.citations,
          sources: result.sources,
          citation_warning: result.citation_warning,
          web_search_warning: result.web_search_warning,
          web_sources: result.web_sources,
        },
      ]);
      void onConversationSaved?.();
      try {
        window.sessionStorage.setItem(STORAGE_KEY, result.conversation_id);
      } catch {
        onNotice?.("Assistant chat is active but will not be restored after this tab closes.");
      }
    } catch (sendError) {
      setMessages((current) => current.slice(0, -1));
      setValue(text);
      setError(sendError.message);
    } finally {
      setSending(false);
    }
  }

  function startFresh() {
    setConversationId(null);
    setMessages([]);
    setError("");
    historyRequested.current = false;
    try {
      window.sessionStorage.removeItem(STORAGE_KEY);
    } catch {
      onNotice?.("Could not clear the saved assistant conversation from this tab.");
    }
  }

  return (
    <>
      {isOpen && (
        <section
          aria-label="Floating AI assistant"
          className="floating-assistant fixed bottom-[130px] right-3 z-40 flex h-[min(580px,calc(100dvh-210px))] w-[min(390px,calc(100vw-24px))] flex-col overflow-hidden rounded-3xl border border-white/90 bg-white/95 shadow-[0_24px_90px_rgba(47,64,111,.2)] backdrop-blur-2xl animate-fade-up sm:right-6"
        >
          <header className="floating-assistant-header flex items-center gap-3 border-b border-white/90 bg-gradient-to-r from-blue-50/90 via-violet-50/80 to-cyan-50/90 px-4 py-3">
            <span className="grid h-9 w-9 place-items-center rounded-xl border border-white bg-white/75 text-brand-600 shadow-sm">
              <BrainCircuit size={20} className="animated-brain" />
            </span>
            <div className="min-w-0 flex-1">
              <h2 className="truncate text-sm font-semibold text-[#293956]">My AI Assistant</h2>
              <p className="mt-0.5 truncate text-[10px] text-slate-500">Grounded in your indexed knowledge</p>
            </div>
            <button
              type="button"
              onClick={startFresh}
              title="Start a new assistant conversation"
              aria-label="Start a new assistant conversation"
              className="floating-assistant-control grid h-8 w-8 place-items-center rounded-lg text-slate-500 transition hover:bg-white hover:text-brand-600"
            >
              <RotateCcw size={15} />
            </button>
            <button
              type="button"
              onClick={() => setIsOpen(false)}
              aria-label="Close assistant"
              className="floating-assistant-control grid h-8 w-8 place-items-center rounded-lg text-slate-500 transition hover:bg-white hover:text-slate-800"
            >
              <X size={17} />
            </button>
          </header>

          <div className="floating-assistant-body flex-1 space-y-3 overflow-y-auto bg-[radial-gradient(ellipse_at_80%_0%,rgba(224,216,255,.25),transparent_35%)] p-3.5">
            {messages.length === 0 && !loadingHistory && (
              <div className="mx-auto mt-8 max-w-[270px] text-center">
                <span className="mx-auto grid h-12 w-12 place-items-center rounded-2xl bg-gradient-to-br from-blue-100 to-violet-100 text-brand-600">
                  <BrainCircuit size={24} />
                </span>
                <p className="mt-3 text-sm font-semibold text-[#293956]">What would you like to know?</p>
                <p className="mt-1 text-xs leading-5 text-slate-500">
                  Ask a question across your indexed documents and websites.
                </p>
              </div>
            )}
            {loadingHistory && (
              <p role="status" className="flex items-center justify-center gap-2 py-5 text-xs text-slate-500">
                <LoaderCircle size={15} className="animate-spin text-brand-500" /> Loading assistant chat…
              </p>
            )}
            {messages.map((message, index) => (
              <article
                key={`${conversationId || "assistant"}-${index}`}
                className={`floating-assistant-message max-w-[92%] rounded-2xl px-3 py-2.5 text-xs leading-5 shadow-sm ${
                  message.role === "user"
                    ? "ml-auto rounded-br-md bg-gradient-to-r from-blue-600 to-violet-700 text-white"
                    : "mr-auto rounded-bl-md border border-white bg-white/90 text-slate-700"
                }`}
              >
                {message.role === "assistant" && message.answer_origin && (
                  <span className="mb-1.5 inline-flex rounded-full border border-blue-100 bg-blue-50 px-2 py-0.5 text-[9px] font-semibold text-slate-700">
                    {ANSWER_ORIGIN_LABELS[message.answer_origin] || "AI-generated answer"}
                  </span>
                )}
                <p className="whitespace-pre-wrap break-words">{message.content}</p>
                {(message.document_citations ||
                  (message.citations || []).filter(
                    (citation) => citation.source_type !== "tavily",
                  )).length > 0 && (
                  <details className="mt-2 border-t border-slate-200/70 pt-2">
                    <summary className="cursor-pointer font-semibold text-brand-600">
                      Document citations ({
                        (message.document_citations ||
                          (message.citations || []).filter(
                            (citation) => citation.source_type !== "tavily",
                          )).length
                      })
                    </summary>
                    <ul className="mt-1.5 space-y-1 text-[10px] leading-4 text-slate-500">
                      {(message.document_citations ||
                        (message.citations || []).filter(
                          (citation) => citation.source_type !== "tavily",
                        )).map((citation, citationIndex) => (
                        <li key={`${citation.label || citation.source_name}-${citationIndex}`}>
                          <span className="font-semibold text-slate-700">
                            {citation.label || citation.source_name || citation.source || "Source"}
                          </span>
                          {citation.page_number ? ` · page ${citation.page_number}` : ""}
                          {citation.url && (
                            <a
                              className="ml-1 text-brand-600 underline"
                              href={citation.url}
                              target="_blank"
                              rel="noreferrer"
                            >
                              Open
                            </a>
                          )}
                          {citation.supporting_passages?.map((passage, passageIndex) => (
                            <span
                              key={`${citation.id || citationIndex}-excerpt-${passageIndex}`}
                              className="mt-1 block border-l-2 border-blue-200 pl-2 text-slate-600"
                            >
                              {passage}
                            </span>
                          ))}
                        </li>
                      ))}
                    </ul>
                  </details>
                )}
                {(message.web_citations ||
                  (message.citations || []).filter(
                    (citation) => citation.source_type === "tavily",
                  )).length > 0 && (
                  <details className="mt-2 border-t border-slate-200/70 pt-2">
                    <summary className="cursor-pointer font-semibold text-brand-600">
                      Web citations ({
                        (message.web_citations ||
                          (message.citations || []).filter(
                            (citation) => citation.source_type === "tavily",
                          )).length
                      })
                    </summary>
                    <ul className="mt-1.5 space-y-1 text-[10px] leading-4 text-slate-500">
                      {(message.web_citations ||
                        (message.citations || []).filter(
                          (citation) => citation.source_type === "tavily",
                        )).map((citation, citationIndex) => (
                        <li key={`${citation.url || citation.source}-${citationIndex}`}>
                          <a
                            className="font-semibold text-brand-700 underline"
                            href={citation.url}
                            target="_blank"
                            rel="noreferrer"
                          >
                            {citation.title || citation.source_name || citation.url}
                          </a>
                          {citation.supporting_passages?.map((passage, passageIndex) => (
                            <span
                              key={`${citation.id || citationIndex}-excerpt-${passageIndex}`}
                              className="mt-1 block border-l-2 border-blue-200 pl-2 text-slate-600"
                            >
                              {passage}
                            </span>
                          ))}
                        </li>
                      ))}
                    </ul>
                  </details>
                )}
                {message.web_search_warning && (
                  <p className="mt-2 rounded-lg bg-amber-50 px-2 py-1.5 text-[10px] text-amber-900">
                    {message.web_search_warning}
                  </p>
                )}
                {message.web_sources?.length > 0 && (
                  <details className="mt-2 border-t border-slate-200/70 pt-2">
                    <summary className="cursor-pointer font-semibold text-brand-600">
                      Web results ({message.web_sources.length})
                    </summary>
                    <ul className="mt-1.5 space-y-2 text-[10px] leading-4 text-slate-600">
                      {message.web_sources.map((source) => (
                        <li key={source.url} className="rounded-lg bg-slate-50 p-2">
                          <a
                            href={source.url}
                            target="_blank"
                            rel="noreferrer"
                            className="font-semibold text-brand-700 underline"
                          >
                            {source.title}
                          </a>
                          <span className="mt-1 block break-all text-slate-500">
                            {source.url}
                          </span>
                          <span className="mt-1 block">{source.excerpt}</span>
                        </li>
                      ))}
                    </ul>
                  </details>
                )}
              </article>
            ))}
            {sending && (
              <ThinkingIndicator compact />
            )}
            <div ref={endRef} />
          </div>

          {error && (
            <div role="alert" className="mx-3 mb-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs leading-5 text-rose-700">
              {error}
            </div>
          )}
          <form
            onSubmit={(event) => {
              event.preventDefault();
              void sendMessage(value);
            }}
            className="floating-assistant-form border-t border-white/90 bg-white/75 p-3"
          >
            <div className="floating-assistant-input flex items-end gap-2 rounded-2xl border border-white bg-white px-2 py-1.5 shadow-sm focus-within:border-blue-200 focus-within:ring-4 focus-within:ring-blue-100/60">
              <label className="sr-only" htmlFor="floating-assistant-input">Ask the assistant</label>
              <textarea
                id="floating-assistant-input"
                rows={1}
                value={value}
                onChange={(event) => setValue(event.target.value)}
                onKeyDown={(event) => {
                  if (enterToSend && event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                    event.preventDefault();
                    void sendMessage(value);
                  }
                }}
                placeholder="Ask a question…"
                className="max-h-24 min-h-9 flex-1 resize-y border-0 bg-transparent px-2 py-2 text-xs leading-5 text-slate-700 outline-none placeholder:text-slate-400 focus:ring-0"
              />
              <button
                type="submit"
                disabled={sending || !value.trim()}
                aria-label={sending ? "Generating answer" : "Send assistant message"}
                className="floating-assistant-send grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-gradient-to-r from-blue-600 to-violet-700 text-white transition hover:shadow-soft disabled:cursor-not-allowed disabled:from-slate-300 disabled:to-slate-300"
              >
                {sending ? <LoaderCircle size={16} className="animate-spin" /> : <ArrowUp size={18} />}
              </button>
            </div>
            <label
              className={`mt-2 flex items-center justify-center gap-1.5 text-[10px] font-medium ${
                webSearchConfigured ? "cursor-pointer text-slate-600" : "cursor-not-allowed text-slate-500"
              }`}
            >
              <input
                type="checkbox"
                checked={webSearchEnabled}
                onChange={(event) => setWebSearchEnabled(event.target.checked)}
                disabled={!webSearchConfigured || sending}
                className="h-3.5 w-3.5 rounded accent-brand-600"
              />
              <Globe2 size={13} className={webSearchEnabled ? "text-brand-600" : ""} />
              Search the Web
            </label>
            {!webSearchConfigured && (
              <p className="mt-1 text-center text-[9px] leading-4 text-slate-500">
                Configure TAVILY_API_KEY in the backend .env and restart to enable web search.
              </p>
            )}
            <p className="mt-1 text-center text-[9px] text-slate-400">Uses the same RAG assistant and source index</p>
          </form>
        </section>
      )}
      {!isOpen && (
        <button
          type="button"
          onClick={() => setIsOpen(true)}
          aria-expanded={false}
          aria-label="Open floating AI assistant"
          className="fixed bottom-[130px] right-3 z-40 grid h-12 w-12 place-items-center rounded-2xl border border-white/90 bg-gradient-to-br from-blue-600 to-violet-700 text-white shadow-[0_10px_30px_rgba(90,107,195,.28)] transition hover:-translate-y-0.5 hover:shadow-[0_14px_38px_rgba(90,107,195,.38)] sm:right-6"
        >
          <MessageCircle size={20} />
        </button>
      )}
    </>
  );
}
