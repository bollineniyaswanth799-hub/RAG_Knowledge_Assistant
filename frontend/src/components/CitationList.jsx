import { ChevronDown, ExternalLink, FileText, Globe2 } from "lucide-react";

export default function CitationList({
  citations = [],
  anchorPrefix = "answer",
  title = "Sources",
}) {
  if (!citations.length) {
    return null;
  }

  return (
    <details className="group mt-4 overflow-hidden rounded-xl border border-blue-100 bg-blue-50/45">
      <summary className="flex cursor-pointer list-none items-center gap-2 px-3.5 py-2.5 text-sm font-semibold text-navy-900 marker:hidden">
        <span className="grid h-6 w-6 place-items-center rounded-lg bg-white text-brand-600">
          <FileText size={14} />
        </span>
        {title} ({citations.length})
        <ChevronDown
          size={16}
          className="ml-auto text-muted transition group-open:rotate-180"
          aria-hidden="true"
        />
      </summary>
      <div className="grid gap-2 border-t border-blue-100 p-2.5 sm:grid-cols-2">
        {citations.map((citation, index) => {
          const citationId = citation.id || `S${index + 1}`;
          const label =
            citation.label || citation.source_name || citation.source || "Source";
          return (
            <article
              id={`citation-${anchorPrefix}-${citationId}`}
              key={`${citation.id || label}-${citation.document_id || index}`}
              className="min-w-0 scroll-mt-4 rounded-lg border border-line bg-white p-3"
            >
              <div className="flex items-start gap-2">
                <span className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-rose-50 text-rose-500">
                  {citation.url ? <Globe2 size={16} /> : <FileText size={16} />}
                </span>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-xs font-semibold text-ink">
                    [{citationId}] {label}
                  </p>
                  <p className="mt-0.5 text-[11px] text-muted">
                    {citation.page_number != null
                      ? `Page ${citation.page_number}`
                      : citation.row_number != null
                        ? `Row ${citation.row_number}`
                        : citation.file_type
                          ? citation.file_type.toUpperCase()
                          : citation.url
                            ? "Website"
                            : "Indexed source"}
                  </p>
                </div>
                {citation.url && (
                  <a
                    href={citation.url}
                    target="_blank"
                    rel="noreferrer"
                    aria-label={`Open ${label}`}
                    className="grid h-7 w-7 shrink-0 place-items-center rounded-md text-muted transition hover:bg-blue-50 hover:text-brand-600"
                  >
                    <ExternalLink size={14} />
                  </a>
                )}
              </div>
              {citation.supporting_passages?.map((passage, passageIndex) => (
                <blockquote
                  key={`${citation.id}-passage-${passageIndex}`}
                  className="mt-2 border-l-2 border-blue-200 pl-2.5 text-xs leading-5 text-slate-600"
                >
                  {passage}
                </blockquote>
              ))}
            </article>
          );
        })}
      </div>
    </details>
  );
}
