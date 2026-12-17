import ReactMarkdown from "react-markdown";
import rehypeHighlight from "rehype-highlight";
import remarkGfm from "remark-gfm";
import { Bot, CircleAlert, Copy, RotateCcw, UserRound } from "lucide-react";

import CitationList from "./CitationList.jsx";

function citationLinkPlugin(citationIds, anchorPrefix) {
  return () => (tree) => {
    function visit(node) {
      if (
        !Array.isArray(node.children) ||
        node.type === "link" ||
        node.type === "linkReference"
      ) {
        return;
      }

      node.children = node.children.flatMap((child) => {
        if (child.type !== "text") {
          visit(child);
          return child;
        }

        return child.value
          .split(/(\[S\d+\])/g)
          .filter(Boolean)
          .map((part) => {
            const citationMatch = /^\[(S\d+)\]$/.exec(part);
            if (!citationMatch || !citationIds.has(citationMatch[1])) {
              return { type: "text", value: part };
            }
            return {
              type: "link",
              url: `#citation-${anchorPrefix}-${citationMatch[1]}`,
              children: [{ type: "text", value: part }],
            };
          });
      });
    }

    visit(tree);
  };
}

export default function ChatMessage({
  message,
  onCopy,
  onRegenerate,
  canRegenerate,
  generating,
  citationAnchorPrefix = "answer",
}) {
  const isUser = message.role === "user";
  const citationIds = new Set(
    (message.citations || [])
      .map((citation) => citation.id)
      .filter((id) => typeof id === "string"),
  );
  const documentCitations =
    message.document_citations ||
    (message.citations || []).filter(
      (citation) => citation.source_type !== "tavily",
    );
  const webCitations =
    message.web_citations ||
    (message.citations || []).filter(
      (citation) => citation.source_type === "tavily",
    );
  const originLabels = {
    uploaded_knowledge: "Based on your uploaded knowledge",
    web_search: "Based on web search",
    mixed: "Based on documents and web search",
    general_knowledge: "Gemini general knowledge",
    uncertain: "Answer may be uncertain",
  };

  function handleCitationClick(event) {
    const href = event.currentTarget.getAttribute("href");
    if (!href?.startsWith("#citation-")) return;
    event.preventDefault();
    const target = document.getElementById(href.slice(1));
    if (!target) return;
    const details = target.closest("details");
    if (details) details.open = true;
    window.requestAnimationFrame(() => {
      target.scrollIntoView({
        behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches
          ? "auto"
          : "smooth",
        block: "center",
      });
    });
  }

  return (
    <article
      className={`flex animate-fade-up gap-2.5 sm:gap-3 ${
        isUser ? "justify-end" : "justify-start"
      }`}
      aria-label={isUser ? "Your message" : "Assistant response"}
    >
      {!isUser && (
        <span className="mt-1 grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-navy-900 to-brand-600 text-white shadow-sm">
          {message.error ? <CircleAlert size={18} /> : <Bot size={18} />}
        </span>
      )}
      <div
        className={`min-w-0 max-w-[min(94%,820px)] rounded-2xl border px-4 py-3 shadow-sm sm:px-5 sm:py-4 ${
          isUser
            ? "border-blue-200 bg-blue-50 text-[#17243a] font-medium"
            : message.error
              ? "chat-error-bubble border-rose-200 bg-rose-50 text-rose-900"
              : "border-line bg-white text-ink"
        }`}
      >
        {isUser ? (
          <p className="whitespace-pre-wrap text-sm leading-6">{message.content}</p>
        ) : (
          <>
            {!message.error && message.answer_origin && (
              <p className="mb-2">
                <span className="inline-flex rounded-full border border-blue-100 bg-blue-50 px-2.5 py-1 text-[10px] font-semibold text-slate-700">
                  {originLabels[message.answer_origin] || "AI-generated answer"}
                </span>
              </p>
            )}
            <div className={`markdown-content${message.error ? " chat-error-content" : ""}`}>
              <ReactMarkdown
                remarkPlugins={[
                  remarkGfm,
                  citationLinkPlugin(citationIds, citationAnchorPrefix),
                ]}
                rehypePlugins={[rehypeHighlight]}
                components={{
                  a: ({ node: _node, ...props }) => {
                    const isCitation = props.href?.startsWith("#citation-");
                    return (
                      <a
                        {...props}
                        onClick={isCitation ? handleCitationClick : props.onClick}
                        target={isCitation ? undefined : "_blank"}
                        rel={isCitation ? undefined : "noreferrer"}
                      />
                    );
                  },
                }}
              >
                {message.content}
              </ReactMarkdown>
            </div>
            {message.citation_warning && (
              <p className="mt-3 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs leading-5 text-amber-900">
                {message.citation_warning}
              </p>
            )}
            {message.web_search_warning && (
              <p className="mt-3 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs leading-5 text-amber-900">
                {message.web_search_warning}
              </p>
            )}
            <CitationList
              citations={documentCitations}
              anchorPrefix={citationAnchorPrefix}
              title="Document citations"
            />
            <CitationList
              citations={webCitations}
              anchorPrefix={citationAnchorPrefix}
              title="Web citations"
            />
            {message.web_sources?.length > 0 && (
              <details className="mt-3 overflow-hidden rounded-xl border border-cyan-200 bg-cyan-50/60">
                <summary className="cursor-pointer px-3 py-2 text-xs font-semibold text-slate-800">
                  Web search results ({message.web_sources.length})
                </summary>
                <ul className="grid gap-2 border-t border-cyan-200 p-2.5">
                  {message.web_sources.map((source) => (
                    <li
                      key={source.url}
                      className="rounded-lg border border-slate-200 bg-white p-3"
                    >
                      <a
                        href={source.url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-xs font-semibold text-brand-700 underline decoration-blue-200 underline-offset-2"
                      >
                        {source.title}
                      </a>
                      <p className="mt-1 break-all text-[10px] text-slate-500">
                        {source.url}
                      </p>
                      <p className="mt-1.5 text-xs leading-5 text-slate-700">
                        {source.excerpt}
                      </p>
                    </li>
                  ))}
                </ul>
              </details>
            )}
            {!message.error && (
              <div className="mt-3 flex items-center gap-1 border-t border-line pt-2">
                <button
                  type="button"
                  onClick={() => onCopy(message.content)}
                  aria-label="Copy answer"
                  className="inline-flex items-center gap-1.5 rounded-lg px-2 py-1.5 text-[11px] font-medium text-muted transition hover:bg-slate-50 hover:text-ink"
                >
                  <Copy size={13} /> Copy
                </button>
                {canRegenerate && (
                  <button
                    type="button"
                    onClick={onRegenerate}
                    disabled={generating}
                    className="inline-flex items-center gap-1.5 rounded-lg px-2 py-1.5 text-[11px] font-medium text-muted transition hover:bg-slate-50 hover:text-ink disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    <RotateCcw size={13} /> Regenerate
                  </button>
                )}
              </div>
            )}
          </>
        )}
      </div>
      {isUser && (
        <span className="mt-1 grid h-8 w-8 shrink-0 place-items-center rounded-full bg-brand-500 text-white">
          <UserRound size={16} />
        </span>
      )}
    </article>
  );
}
