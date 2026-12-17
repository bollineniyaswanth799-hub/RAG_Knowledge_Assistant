import { useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  FileImage,
  FileText,
  FolderPlus,
  Globe2,
  MessageSquarePlus,
  Plus,
  Trash2,
  Pencil,
  Sparkles,
} from "lucide-react";

function SourceIcon({ source }) {
  return source.url ? <Globe2 size={16} /> : <FileText size={16} />;
}

export default function ProjectsWorkspace({
  projects,
  project,
  sources,
  loading,
  onOpenProject,
  onCreateProject,
  onRenameProject,
  onDeleteProject,
  onAttachSource,
  onDetachSource,
  onStartConversation,
  onOpenConversation,
}) {
  const [projectName, setProjectName] = useState("");
  const [sourceToAdd, setSourceToAdd] = useState("");
  const attachedIds = new Set((project?.sources || []).map((source) => source.document_id));
  const availableSources = (sources || []).filter(
    (source) => !attachedIds.has(source.document_id),
  );

  function createProject(event) {
    event.preventDefault();
    const name = projectName.trim();
    if (!name) return;
    onCreateProject(name);
    setProjectName("");
  }

  function renameProject(item) {
    const name = window.prompt("Rename project", item.name)?.trim();
    if (name && name !== item.name) onRenameProject(item.id, name);
  }

  function deleteProject(item) {
    if (window.confirm(`Delete "${item.name}"? Its source links will be removed, but indexed data and conversations will be kept.`)) {
      onDeleteProject(item.id);
    }
  }

  if (project) {
    return (
      <section className="mx-auto w-full max-w-6xl animate-fade-up space-y-5 px-4 py-6 sm:px-7">
        <button
          type="button"
          onClick={() => onOpenProject(null)}
          className="inline-flex items-center gap-2 text-sm font-medium text-muted transition hover:text-brand-600"
        >
          <ArrowLeft size={16} /> All projects
        </button>
        <header className="overflow-hidden rounded-3xl border border-white/90 bg-gradient-to-br from-blue-50/90 via-white/80 to-violet-50/90 p-5 text-[#293956] shadow-[0_16px_50px_rgba(87,105,154,.08)] sm:p-8">
          <div className="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
            <div className="min-w-0">
              <span className="mb-3 inline-flex h-10 w-10 items-center justify-center rounded-xl border border-white bg-white/80 text-brand-600 shadow-sm">
                <FolderPlus size={20} />
              </span>
              <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand-600">Project workspace</p>
              <h1 className="mt-1 break-words text-2xl font-semibold tracking-tight sm:text-3xl">{project.name}</h1>
              <p className="mt-2 text-sm text-slate-500">
                {project.sources.length} sources · {project.conversations.length} conversations
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => renameProject(project)}
                className="inline-flex items-center gap-2 rounded-xl border border-white bg-white/75 px-3.5 py-2.5 text-sm font-medium text-slate-600 shadow-sm transition hover:bg-white"
              >
                <Pencil size={15} /> Rename
              </button>
              <button
                type="button"
                onClick={() => onStartConversation(project.id)}
                className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-700 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:-translate-y-0.5 hover:shadow-soft"
              >
                <MessageSquarePlus size={16} /> New project chat
              </button>
            </div>
          </div>
        </header>

        <div className="grid gap-4 lg:grid-cols-[minmax(0,1.3fr)_minmax(280px,.7fr)]">
          <section className="rounded-2xl border border-line bg-white p-4 shadow-soft sm:p-5">
            <div className="flex items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold text-navy-900">Project sources</h2>
                <p className="mt-1 text-xs leading-5 text-muted">
                  Project chats search only sources attached here. Removing a source only removes this link.
                </p>
              </div>
              <span className="rounded-full bg-blue-50 px-2.5 py-1 text-xs font-semibold text-brand-600">
                {project.sources.length}
              </span>
            </div>
            <form
              className="mt-4 flex flex-col gap-2 sm:flex-row"
              onSubmit={(event) => {
                event.preventDefault();
                if (!sourceToAdd) return;
                onAttachSource(project.id, sourceToAdd);
                setSourceToAdd("");
              }}
            >
              <select
                aria-label="Choose an indexed source to add to project"
                value={sourceToAdd}
                onChange={(event) => setSourceToAdd(event.target.value)}
                className="min-w-0 flex-1 rounded-xl border border-line bg-white px-3 py-2.5 text-sm text-ink outline-none focus:border-blue-300"
                disabled={!availableSources.length}
              >
                <option value="">
                  {availableSources.length ? "Choose an indexed source" : "No other indexed sources available"}
                </option>
                {availableSources.map((source) => (
                  <option key={source.document_id} value={source.document_id}>
                    {source.source_name}
                  </option>
                ))}
              </select>
              <button
                type="submit"
                disabled={!sourceToAdd}
                className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl bg-brand-500 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-600 disabled:cursor-not-allowed disabled:bg-slate-300"
              >
                <Plus size={16} /> Add source
              </button>
            </form>
            <p className="mt-2 text-[11px] leading-5 text-muted">
              Index new files or websites from Chats first, then attach them here. Source data remains in the shared knowledge index.
            </p>

            <div className="mt-4 divide-y divide-line">
              {project.sources.length ? project.sources.map((source) => (
                <div key={source.document_id} className="flex items-center gap-3 py-3">
                  <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-blue-50 text-brand-600">
                    <SourceIcon source={source} />
                  </span>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-ink">{source.source_name}</p>
                    <p className="mt-0.5 text-xs text-muted">
                      {source.chunk_count} chunks
                      {source.file_type ? ` · ${source.file_type.toUpperCase()}` : ""}
                    </p>
                  </div>
                  <button
                    type="button"
                    aria-label={`Remove ${source.source_name} from project`}
                    onClick={() => onDetachSource(project.id, source.document_id)}
                    className="grid h-8 w-8 shrink-0 place-items-center rounded-lg text-slate-400 transition hover:bg-rose-50 hover:text-rose-600"
                  >
                    <Trash2 size={15} />
                  </button>
                </div>
              )) : (
                <div className="py-8 text-center">
                  <FileImage size={24} className="mx-auto text-slate-300" />
                  <p className="mt-2 text-sm font-medium text-ink">No sources attached yet</p>
                  <p className="mt-1 text-xs text-muted">Attach an indexed document or website to ground project chats.</p>
                </div>
              )}
            </div>
          </section>

          <section className="rounded-2xl border border-line bg-white p-4 shadow-soft sm:p-5">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-navy-900">Project conversations</h2>
              <span className="text-xs text-muted">{project.conversations.length}</span>
            </div>
            <div className="mt-3 space-y-1">
              {project.conversations.length ? project.conversations.map((conversation) => (
                <button
                  type="button"
                  key={conversation.id}
                  onClick={() => onOpenConversation(conversation.id)}
                  className="group flex w-full items-center gap-3 rounded-xl px-2.5 py-3 text-left transition hover:bg-blue-50"
                >
                  <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-slate-50 text-brand-600 group-hover:bg-white">
                    <MessageSquarePlus size={16} />
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-sm font-medium text-ink">{conversation.title}</span>
                    <span className="mt-0.5 block text-[11px] text-muted">
                      {conversation.archived ? "Archived" : "Recent"}
                    </span>
                  </span>
                  <ArrowRight size={15} className="text-slate-300 transition group-hover:translate-x-0.5 group-hover:text-brand-500" />
                </button>
              )) : (
                <p className="rounded-xl border border-dashed border-line px-3 py-6 text-center text-xs leading-5 text-muted">
                  Start a project chat to keep its questions and follow-ups together.
                </p>
              )}
            </div>
          </section>
        </div>
      </section>
    );
  }

  return (
    <section className="mx-auto w-full max-w-6xl animate-fade-up space-y-6 px-4 py-6 sm:px-7">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.15em] text-brand-600">
            <Sparkles size={14} /> Organized knowledge
          </p>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-navy-900 sm:text-3xl">Projects</h1>
          <p className="mt-1.5 max-w-xl text-sm leading-6 text-muted">
            Keep sources and conversations together. Each project chat searches only its attached sources.
          </p>
        </div>
        <form onSubmit={createProject} className="flex w-full max-w-md gap-2">
          <input
            value={projectName}
            onChange={(event) => setProjectName(event.target.value)}
            maxLength={80}
            placeholder="Name a new project"
            aria-label="New project name"
            className="min-w-0 flex-1 rounded-xl border border-line bg-white px-3.5 py-2.5 text-sm text-ink outline-none transition focus:border-blue-300 focus:ring-4 focus:ring-blue-100/70"
          />
          <button
            type="submit"
            disabled={!projectName.trim() || loading}
            className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-brand-500 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-600 disabled:cursor-not-allowed disabled:bg-slate-300"
          >
            <FolderPlus size={16} /> Create
          </button>
        </form>
      </header>

      {loading && !projects.length ? (
        <p role="status" className="rounded-2xl border border-line bg-white p-5 text-sm text-muted">Loading projects…</p>
      ) : projects.length ? (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {projects.map((item) => (
            <article key={item.id} className="group rounded-2xl border border-line bg-white p-4 shadow-soft transition duration-200 hover:-translate-y-0.5 hover:border-blue-200 hover:shadow-panel">
              <div className="flex items-start gap-3">
                <button
                  type="button"
                  aria-label={`Open ${item.name}`}
                  onClick={() => onOpenProject(item.id)}
                  className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-blue-50 to-cyan-50 text-brand-600 transition group-hover:scale-105"
                >
                  <FolderPlus size={20} />
                </button>
                <div className="min-w-0 flex-1">
                  <button type="button" onClick={() => onOpenProject(item.id)} className="block max-w-full truncate text-left text-sm font-semibold text-navy-900 hover:text-brand-600">
                    {item.name}
                  </button>
                  <p className="mt-1 text-xs text-muted">{item.source_count} sources · {item.conversation_count} chats</p>
                </div>
                <details className="relative">
                  <summary className="grid h-8 w-8 cursor-pointer list-none place-items-center rounded-lg text-muted hover:bg-slate-50 [&::-webkit-details-marker]:hidden">•••</summary>
                  <div className="absolute right-0 top-9 z-20 w-36 rounded-xl border border-line bg-white p-1.5 shadow-panel">
                    <button type="button" onClick={() => renameProject(item)} className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-left text-xs hover:bg-slate-50">
                      <Pencil size={14} /> Rename
                    </button>
                    <button type="button" onClick={() => deleteProject(item)} className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-left text-xs text-rose-600 hover:bg-rose-50">
                      <Trash2 size={14} /> Delete
                    </button>
                  </div>
                </details>
              </div>
              <button
                type="button"
                onClick={() => onOpenProject(item.id)}
                className="mt-4 flex w-full items-center justify-between border-t border-line pt-3 text-xs font-semibold text-brand-600"
              >
                Open project <ArrowRight size={14} className="transition group-hover:translate-x-0.5" />
              </button>
            </article>
          ))}
        </div>
      ) : (
        <div className="rounded-3xl border border-dashed border-blue-200 bg-white/70 px-5 py-12 text-center">
          <div className="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-blue-50 text-brand-500">
            <FolderPlus size={25} />
          </div>
          <h2 className="mt-4 text-base font-semibold text-navy-900">Your first project starts here</h2>
          <p className="mx-auto mt-1.5 max-w-md text-sm leading-6 text-muted">
            Create a project, attach indexed sources, and keep the related conversations in one workspace.
          </p>
        </div>
      )}
    </section>
  );
}
