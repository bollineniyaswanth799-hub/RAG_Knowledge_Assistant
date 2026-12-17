import { useState } from "react";
import {
  AlertCircle,
  Download,
  Image,
  ImagePlus,
  Sparkles,
} from "lucide-react";

export default function ImageStudio({ imageStatus, sources }) {
  const [mode, setMode] = useState("prompt");
  const [prompt, setPrompt] = useState("");
  const [sourceId, setSourceId] = useState("");
  const configured = Boolean(imageStatus?.configured);

  return (
    <section className="mx-auto w-full max-w-6xl animate-fade-up space-y-5 px-4 py-6 sm:px-7">
      <header className="overflow-hidden rounded-3xl border border-white/90 bg-gradient-to-br from-blue-50/90 via-white/80 to-violet-50/90 p-5 text-[#293956] shadow-[0_16px_50px_rgba(87,105,154,.08)] sm:p-8">
        <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.17em] text-brand-600">
          <Sparkles size={14} /> Creative workspace
        </p>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight sm:text-3xl">Image Studio</h1>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-500">
          Create visual concepts from a prompt or your indexed knowledge sources.
        </p>
      </header>

      {!configured && (
        <div role="status" className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-amber-950">
          <AlertCircle size={19} className="mt-0.5 shrink-0 text-amber-600" />
          <div>
            <p className="text-sm font-semibold">Image generation is not configured</p>
            <p className="mt-1 text-xs leading-5 text-amber-900/80">
              {imageStatus?.message || "A supported image-generation provider must be configured on the backend before images can be created."}
              {" "}No preview images are generated or simulated.
            </p>
          </div>
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(300px,.85fr)]">
        <section className="rounded-2xl border border-line bg-white p-4 shadow-soft sm:p-5">
          <div className="grid grid-cols-2 gap-2 rounded-xl bg-slate-50 p-1">
            <button
              type="button"
              onClick={() => setMode("prompt")}
              aria-pressed={mode === "prompt"}
              className={`rounded-lg px-3 py-2.5 text-xs font-semibold transition ${mode === "prompt" ? "bg-white text-brand-600 shadow-sm" : "text-muted hover:text-ink"}`}
            >
              Custom prompt
            </button>
            <button
              type="button"
              onClick={() => setMode("knowledge")}
              aria-pressed={mode === "knowledge"}
              className={`rounded-lg px-3 py-2.5 text-xs font-semibold transition ${mode === "knowledge" ? "bg-white text-brand-600 shadow-sm" : "text-muted hover:text-ink"}`}
            >
              Use knowledge
            </button>
          </div>

          {mode === "knowledge" && (
            <div className="mt-4">
              <label htmlFor="image-source" className="mb-1.5 block text-xs font-semibold text-ink">
                Indexed source
              </label>
              <select
                id="image-source"
                value={sourceId}
                onChange={(event) => setSourceId(event.target.value)}
                disabled={!sources?.length}
                className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink disabled:bg-slate-50"
              >
                <option value="">Select a source</option>
                {(sources || []).map((source) => (
                  <option key={source.document_id} value={source.document_id}>
                    {source.source_name}
                  </option>
                ))}
              </select>
              {!sources?.length && (
                <p className="mt-1.5 text-[11px] text-muted">Index a document or website first.</p>
              )}
            </div>
          )}

          <label htmlFor="image-prompt" className="mb-1.5 mt-4 block text-xs font-semibold text-ink">
            {mode === "knowledge" ? "Review and edit the visual prompt" : "Describe the image"}
          </label>
          <textarea
            id="image-prompt"
            value={prompt}
            onChange={(event) => setPrompt(event.target.value)}
            rows={5}
            maxLength={4000}
            placeholder={mode === "knowledge"
              ? "A grounded image prompt will be available when an image provider is configured."
              : "Describe the scene, style, lighting, composition, and mood…"}
            className="w-full resize-y rounded-xl border border-line bg-white px-3.5 py-3 text-sm leading-6 text-ink outline-none transition placeholder:text-muted focus:border-blue-300 focus:ring-4 focus:ring-blue-100/70"
          />

          <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-end">
            <div className="min-w-0 flex-1">
              <label htmlFor="image-model" className="mb-1.5 block text-xs font-semibold text-ink">Image model</label>
              <select id="image-model" disabled={!imageStatus?.available_models?.length} className="w-full rounded-xl border border-line bg-slate-50 px-3 py-2.5 text-sm text-muted">
                {imageStatus?.available_models?.length
                  ? imageStatus.available_models.map((model) => <option key={model}>{model}</option>)
                  : <option>No configured model available</option>}
              </select>
            </div>
            <button
              type="button"
              disabled={!configured || !prompt.trim() || (mode === "knowledge" && !sourceId)}
              title={!configured ? "Configure an image-generation provider on the backend first" : undefined}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-brand-500 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-600 disabled:cursor-not-allowed disabled:bg-slate-300"
            >
              <ImagePlus size={16} /> Generate image
            </button>
          </div>
          <p className="mt-3 text-[11px] leading-5 text-muted">
            Provider credentials must remain in the backend environment. They are never sent to this browser.
          </p>
        </section>

        <section aria-label="Image preview" className="flex min-h-[320px] flex-col rounded-2xl border border-line bg-white p-4 shadow-soft sm:p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-navy-900">Preview</h2>
            <button
              type="button"
              disabled
              aria-label="Download generated image"
              className="grid h-8 w-8 place-items-center rounded-lg text-slate-300"
            >
              <Download size={16} />
            </button>
          </div>
          <div className="my-4 grid flex-1 place-items-center rounded-xl border border-dashed border-line bg-[radial-gradient(ellipse_at_50%_42%,rgba(38,120,232,.08),transparent_58%)]">
            <div className="px-5 py-8 text-center">
              <span className="mx-auto grid h-14 w-14 place-items-center rounded-2xl border border-blue-100 bg-white text-brand-500 shadow-soft">
                <Image size={24} />
              </span>
              <p className="mt-4 text-sm font-semibold text-navy-900">Your image will appear here</p>
              <p className="mx-auto mt-1.5 max-w-xs text-xs leading-5 text-muted">
                Generation and downloads become available after a real image service is configured.
              </p>
            </div>
          </div>
        </section>
      </div>
    </section>
  );
}
