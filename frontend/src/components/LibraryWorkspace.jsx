import { useRef, useState } from "react";
import {
  AlertCircle,
  Check,
  CheckCircle2,
  ChevronDown,
  FileText,
  Globe2,
  LoaderCircle,
  Plus,
  RefreshCw,
  Trash2,
  Upload,
} from "lucide-react";

import ThinkingIndicator from "./ThinkingIndicator.jsx";

const ACCEPTED_FILES = ".pdf,.docx,.txt,.md,.csv";

function SourceCard({ source, selected, onToggle, onRemove }) {
  const isWebsite = Boolean(source.url);
  return (
    <article className="rounded-2xl border border-slate-200/80 bg-white/95 p-3.5 shadow-[0_8px_24px_rgba(47,64,111,.06)] transition hover:bg-white sm:p-4">
      <div className="flex items-start gap-3">
        <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-blue-50 to-violet-50 text-brand-600">
          {isWebsite ? <Globe2 size={19} /> : <FileText size={19} />}
        </span>
        <div className="min-w-0 flex-1">
          <h3 className="truncate text-sm font-semibold text-[#293956]" title={source.source_name}>
            {source.source_name}
          </h3>
          <p className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-[11px] text-slate-500">
            <span>{source.chunk_count} chunks</span>
            {source.file_type && <span>{source.file_type.toUpperCase()}</span>}
            <span>{isWebsite ? "Website" : "Document"}</span>
          </p>
          {source.url && (
            <a
              href={source.url}
              target="_blank"
              rel="noreferrer"
              className="mt-1.5 block truncate text-xs text-brand-600 underline decoration-blue-200 underline-offset-2 hover:text-brand-700"
              title={source.url}
            >
              {source.url}
            </a>
          )}
          {source.page_numbers?.length > 0 && (
            <details className="mt-2 text-[11px] text-slate-500">
              <summary className="flex w-fit cursor-pointer items-center gap-1">
                Page references <ChevronDown size={12} />
              </summary>
              <p className="mt-1 leading-5">{source.page_numbers.join(", ")}</p>
            </details>
          )}
        </div>
        <div className="flex shrink-0 items-center gap-1">
          <button
            type="button"
            onClick={() => onToggle(source.document_id)}
            aria-pressed={selected}
            title={selected ? "Exclude from the next chat" : "Use in the next chat"}
            className={`grid h-9 w-9 place-items-center rounded-xl border transition ${
              selected
                ? "border-blue-200 bg-blue-50 text-brand-600"
                : "border-transparent text-slate-400 hover:border-slate-200 hover:bg-white hover:text-brand-600"
            }`}
          >
            <Check size={16} />
          </button>
          <button
            type="button"
            onClick={() => onRemove(source)}
            aria-label={`Remove ${source.source_name}`}
            title="Remove indexed source"
            className="grid h-9 w-9 place-items-center rounded-xl text-slate-400 transition hover:bg-rose-50 hover:text-rose-600"
          >
            <Trash2 size={16} />
          </button>
        </div>
      </div>
    </article>
  );
}

function UploadRecord({ upload, checked, onToggle }) {
  const statusStyles = {
    Uploaded: "bg-blue-50 text-blue-700",
    Processing: "bg-violet-50 text-violet-700",
    Indexed: "bg-emerald-50 text-emerald-700",
    Failed: "bg-rose-50 text-rose-700",
  };
  return (
    <label className="flex cursor-pointer items-start gap-3 rounded-xl border border-slate-200/80 bg-white/95 px-3 py-2.5">
      <input
        type="checkbox"
        checked={checked}
        disabled={upload.status !== "Uploaded"}
        onChange={() => onToggle(upload.upload_id)}
        className="mt-1 accent-brand-500"
      />
      <FileText size={17} className="mt-0.5 shrink-0 text-brand-600" />
      <span className="min-w-0 flex-1">
        <span className="block truncate text-xs font-medium text-slate-700">{upload.name}</span>
        {upload.error && <span className="mt-1 block text-[11px] text-rose-600">{upload.error}</span>}
      </span>
      <span className={`shrink-0 rounded-full px-2 py-1 text-[10px] font-semibold ${statusStyles[upload.status] || "bg-slate-100 text-slate-600"}`}>
        {upload.status}
      </span>
    </label>
  );
}

export default function LibraryWorkspace({
  sources,
  uploads,
  stats,
  selectedSourceIds,
  onToggleSource,
  onUploadFiles,
  onIndexSources,
  onRemoveSource,
  uploadsBusy,
  indexingBusy,
  onRefresh,
  loading,
}) {
  const fileInputRef = useRef(null);
  const dragDepthRef = useRef(0);
  const [urlText, setUrlText] = useState("");
  const [crawlSameHost, setCrawlSameHost] = useState(false);
  const [maxPages, setMaxPages] = useState(20);
  const [filter, setFilter] = useState("all");
  const [selectedUploadIds, setSelectedUploadIds] = useState([]);
  const [dragActive, setDragActive] = useState(false);
  const pendingUploads = uploads.filter((item) => item.status === "Uploaded");
  const selectedUploads = pendingUploads.filter((item) =>
    selectedUploadIds.includes(item.upload_id),
  );
  const normalizedFilter = filter.toLocaleLowerCase();
  const visibleSources = sources.filter((source) => {
    if (normalizedFilter === "all") return true;
    return (source.url ? "website" : "document") === normalizedFilter;
  });

  function chooseFiles(event) {
    const files = Array.from(event.target.files || []);
    if (files.length) onUploadFiles(files);
    event.target.value = "";
  }

  function handleDragEnter(event) {
    event.preventDefault();
    event.stopPropagation();
    if (uploadsBusy) return;
    dragDepthRef.current += 1;
    setDragActive(true);
  }

  function handleDragOver(event) {
    event.preventDefault();
    event.stopPropagation();
    event.dataTransfer.dropEffect = uploadsBusy ? "none" : "copy";
  }

  function handleDragLeave(event) {
    event.preventDefault();
    event.stopPropagation();
    dragDepthRef.current = Math.max(0, dragDepthRef.current - 1);
    if (dragDepthRef.current === 0) setDragActive(false);
  }

  function handleDrop(event) {
    event.preventDefault();
    event.stopPropagation();
    dragDepthRef.current = 0;
    setDragActive(false);
    if (uploadsBusy) return;
    const files = Array.from(event.dataTransfer.files || []);
    if (files.length) onUploadFiles(files);
  }

  async function submitIndexing(event) {
    event.preventDefault();
    const failedUrls = await onIndexSources(
      selectedUploads,
      urlText,
      crawlSameHost,
      maxPages,
    );
    if (Array.isArray(failedUrls)) setUrlText(failedUrls.join("\n"));
  }

  return (
    <section className="mx-auto w-full max-w-6xl animate-fade-up space-y-5 px-4 py-5 sm:px-7 sm:py-7">
      <header className="rounded-3xl border border-white/90 bg-white/90 p-5 shadow-[0_16px_50px_rgba(47,64,111,.08)] backdrop-blur-xl sm:p-7">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
          <div className="max-w-2xl">
            <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-brand-600">
              <span className="h-2 w-2 rounded-full bg-gradient-to-r from-blue-400 to-violet-400" />
              Your knowledge library
            </p>
            <h1 className="mt-2 text-2xl font-bold tracking-tight text-[#233454] sm:text-3xl">Sources</h1>
            <p className="mt-2 text-sm leading-6 text-slate-500">
              Add documents and websites to your knowledge index, then use them in grounded conversations.
            </p>
          </div>
          <button
            type="button"
            onClick={onRefresh}
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 self-start rounded-xl border border-white bg-white/80 px-3.5 py-2.5 text-sm font-medium text-slate-600 shadow-sm transition hover:bg-white disabled:opacity-60 sm:self-auto"
          >
            <RefreshCw size={15} className={loading ? "animate-spin" : ""} /> Refresh
          </button>
        </div>
        <div className="mt-5 grid grid-cols-2 gap-3 sm:max-w-md">
          <div className="rounded-2xl border border-white bg-white/70 px-4 py-3">
            <p className="text-xs text-slate-500">Documents indexed</p>
            <p className="mt-1 text-xl font-bold text-[#293956]">{stats?.document_count ?? "—"}</p>
          </div>
          <div className="rounded-2xl border border-white bg-white/70 px-4 py-3">
            <p className="text-xs text-slate-500">Knowledge chunks</p>
            <p className="mt-1 text-xl font-bold text-[#293956]">{stats?.chunk_count ?? "—"}</p>
          </div>
        </div>
      </header>

      {(uploadsBusy || indexingBusy) && (
        <ThinkingIndicator
          compact
          videoSrc="/assets/ai-processing.mp4"
          title={uploadsBusy ? "Uploading your documents…" : "AI is analyzing your documents…"}
          detail={
            uploadsBusy
              ? "Uploading and validating files…"
              : "Extracting, chunking, and indexing…"
          }
        />
      )}

      <div className="grid items-start gap-4 xl:grid-cols-[minmax(0,1.15fr)_minmax(340px,.85fr)]">
        <section className="rounded-3xl border border-white/90 bg-white/90 p-4 shadow-[0_12px_36px_rgba(47,64,111,.07)] backdrop-blur-xl sm:p-5">
          <div className="flex items-center gap-3">
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br from-blue-100 to-violet-100 text-brand-600">
              <Upload size={19} />
            </span>
            <div>
              <h2 className="text-base font-semibold text-[#293956]">Add knowledge sources</h2>
              <p className="mt-0.5 text-xs text-slate-500">Upload supported files or index public websites.</p>
            </div>
          </div>

          <div
            onDragEnter={handleDragEnter}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            role="region"
            aria-label="Drag and drop supported files to upload"
            className={`mt-4 rounded-2xl border border-dashed p-4 text-center transition-colors duration-200 ${
              dragActive
                ? "border-blue-400 bg-blue-50 ring-4 ring-blue-100/70"
                : "border-blue-200 bg-gradient-to-br from-blue-50/60 via-white/75 to-violet-50/60"
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              multiple
              accept={ACCEPTED_FILES}
              onChange={chooseFiles}
              className="sr-only"
              aria-label="Choose PDF, DOCX, TXT, Markdown, or CSV files"
            />
            <p className="text-sm font-medium text-slate-700">
              {dragActive ? "Drop your files to upload" : "PDF, DOCX, TXT, MD, or CSV"}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              {dragActive
                ? "Release to upload supported files."
                : "Drag and drop files here, or choose them below."}
            </p>
            <p className="mt-1 text-[11px] text-slate-500">
              Uploads are validated and limited by the backend.
            </p>
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              disabled={uploadsBusy}
              className="mt-3 inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-700 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:-translate-y-0.5 hover:shadow-soft disabled:opacity-60"
            >
              {uploadsBusy ? <LoaderCircle size={16} className="animate-spin" /> : <Plus size={16} />}
              {uploadsBusy ? "Uploading…" : "Choose files"}
            </button>
          </div>

          {uploads.length > 0 && (
            <div className="mt-4 space-y-2" aria-label="Upload status">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-semibold text-slate-700">Upload status</h3>
                <span className="text-[11px] text-slate-500">{uploads.length}</span>
              </div>
              {uploads.map((upload, index) => (
                <UploadRecord
                  key={upload.upload_id || `${upload.name}-${index}`}
                  upload={upload}
                  checked={selectedUploadIds.includes(upload.upload_id)}
                  onToggle={(uploadId) =>
                    setSelectedUploadIds((current) =>
                      current.includes(uploadId)
                        ? current.filter((id) => id !== uploadId)
                        : [...current, uploadId],
                    )
                  }
                />
              ))}
            </div>
          )}

          <form onSubmit={submitIndexing} className="mt-5 border-t border-white/90 pt-4">
            <label htmlFor="website-urls" className="text-xs font-semibold text-slate-700">
              Website URLs
            </label>
            <p className="mt-1 text-[11px] leading-5 text-slate-500">
              Add one public http(s) URL per line. Backend safeguards validate URLs and respect robots.txt and rate limits.
            </p>
            <textarea
              id="website-urls"
              value={urlText}
              onChange={(event) => setUrlText(event.target.value)}
              rows={3}
              placeholder={"https://example.com/article\nhttps://docs.example.com/guide"}
              className="mt-2 w-full resize-y rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700 outline-none transition placeholder:text-slate-500 focus:border-blue-300 focus:ring-4 focus:ring-blue-100/60"
            />
            <label className="mt-3 flex cursor-pointer items-start gap-2.5 text-xs text-slate-600">
              <input
                type="checkbox"
                checked={crawlSameHost}
                onChange={(event) => setCrawlSameHost(event.target.checked)}
                className="mt-0.5 accent-brand-500"
              />
              <span>
                Crawl linked pages on the same domain
                <span className="mt-0.5 block text-[11px] text-slate-500">The backend applies its configured maximum page limit.</span>
              </span>
            </label>
            {crawlSameHost && (
              <label className="mt-3 flex items-center justify-between gap-3 text-xs text-slate-600">
                Maximum pages
                <input
                  type="number"
                  min="1"
                  max="100"
                  value={maxPages}
                  onChange={(event) => setMaxPages(Math.max(1, Number(event.target.value) || 1))}
                  className="w-24 rounded-lg border border-white bg-white px-2.5 py-2 text-sm text-slate-700 outline-none focus:border-blue-200"
                />
              </label>
            )}
            <button
              type="submit"
              disabled={indexingBusy || (!selectedUploads.length && !urlText.trim())}
              className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-700 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:shadow-soft disabled:cursor-not-allowed disabled:from-slate-300 disabled:to-slate-300"
            >
              {indexingBusy ? <LoaderCircle size={16} className="animate-spin" /> : <Plus size={16} />}
              {indexingBusy ? "Indexing sources…" : "Index selected sources"}
            </button>
          </form>
        </section>

        <section className="min-w-0 rounded-3xl border border-white/90 bg-white/90 p-4 shadow-[0_12px_36px_rgba(47,64,111,.07)] backdrop-blur-xl sm:p-5">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-base font-semibold text-[#293956]">Indexed sources</h2>
              <p className="mt-1 text-xs text-slate-500">
                {sources.length} source{sources.length === 1 ? "" : "s"} available to ground your chats.
              </p>
            </div>
            <label className="sr-only" htmlFor="library-filter">Filter indexed sources</label>
            <select
              id="library-filter"
              value={filter}
              onChange={(event) => setFilter(event.target.value)}
              className="rounded-xl border border-white bg-white/80 px-3 py-2 text-xs font-medium text-slate-600 outline-none focus:border-blue-200"
            >
              <option value="all">All sources</option>
              <option value="document">Documents</option>
              <option value="website">Websites</option>
            </select>
          </div>
          {selectedSourceIds.length > 0 && (
            <div className="mt-3 flex items-center gap-2 rounded-xl border border-blue-100 bg-blue-50/75 px-3 py-2 text-xs text-blue-800">
              <CheckCircle2 size={15} />
              {selectedSourceIds.length} source{selectedSourceIds.length === 1 ? "" : "s"} selected for the next assistant chat.
            </div>
          )}
          <div className="mt-4 space-y-2.5">
            {visibleSources.length ? (
              visibleSources.map((source) => (
                <SourceCard
                  key={source.document_id}
                  source={source}
                  selected={selectedSourceIds.includes(source.document_id)}
                  onToggle={onToggleSource}
                  onRemove={onRemoveSource}
                />
              ))
            ) : loading ? (
              <div role="status" className="flex items-center justify-center gap-2 rounded-2xl border border-white bg-white/70 px-4 py-10 text-sm text-slate-500">
                <LoaderCircle size={17} className="animate-spin text-brand-500" /> Loading indexed sources…
              </div>
            ) : (
              <div className="rounded-2xl border border-dashed border-blue-200 bg-white/55 px-4 py-10 text-center">
                <span className="mx-auto grid h-12 w-12 place-items-center rounded-2xl bg-gradient-to-br from-blue-50 to-violet-50 text-brand-500">
                  {filter === "website" ? <Globe2 size={21} /> : <AlertCircle size={21} />}
                </span>
                <h3 className="mt-3 text-sm font-semibold text-slate-700">No indexed sources yet</h3>
                <p className="mt-1 text-xs leading-5 text-slate-500">
                  Add a supported file or website and index it to make it searchable.
                </p>
              </div>
            )}
          </div>
        </section>
      </div>
    </section>
  );
}
