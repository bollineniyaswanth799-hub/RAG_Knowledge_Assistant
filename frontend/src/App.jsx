import {
  lazy,
  Suspense,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";
import {
  AlertCircle,
  CheckCircle2,
  LoaderCircle,
  Trash2,
} from "lucide-react";

import { api, getClientSession } from "./api/client.js";
import ChatComposer from "./components/ChatComposer.jsx";
import Dashboard from "./components/Dashboard.jsx";
import FloatingAssistant from "./components/FloatingAssistant.jsx";
import Header from "./components/Header.jsx";
import ImageStudio from "./components/ImageStudio.jsx";
import IntroScreen from "./components/IntroScreen.jsx";
import LibraryWorkspace from "./components/LibraryWorkspace.jsx";
import ProjectsWorkspace from "./components/ProjectsWorkspace.jsx";
import SettingsPage from "./components/SettingsPage.jsx";
import Sidebar from "./components/Sidebar.jsx";
import ThinkingIndicator from "./components/ThinkingIndicator.jsx";

const ChatMessage = lazy(() => import("./components/ChatMessage.jsx"));
const INTRO_SEEN_KEY = "rag-knowledge-assistant-intro-seen";

function readPreference(key, fallback) {
  try {
    const stored = window.localStorage.getItem(key);
    return stored === null ? fallback : stored;
  } catch {
    return fallback;
  }
}

function shouldShowIntro() {
  try {
    return (
      readPreference("rag-knowledge-assistant-intro", "true") === "true" &&
      window.sessionStorage.getItem(INTRO_SEEN_KEY) !== "true" &&
      !window.matchMedia("(prefers-reduced-motion: reduce)").matches
    );
  } catch {
    return false;
  }
}

function WorkspaceNotice({ notice, onDismiss }) {
  if (!notice) return null;
  const Icon = notice.kind === "success" ? CheckCircle2 : AlertCircle;
  const color =
    notice.kind === "success"
      ? "border-emerald-200 bg-emerald-50 text-emerald-800"
      : "border-rose-200 bg-rose-50 text-rose-800";
  return (
    <div
      role={notice.kind === "success" ? "status" : "alert"}
      className={`mb-4 flex items-start gap-2 rounded-xl border px-3.5 py-3 text-sm ${color}`}
    >
      <Icon size={17} className="mt-0.5 shrink-0" />
      <p className="flex-1 leading-5">{notice.message}</p>
      <button
        type="button"
        onClick={onDismiss}
        aria-label="Dismiss message"
        className="rounded px-1 text-current/70 hover:text-current"
      >
        ×
      </button>
    </div>
  );
}

function ConversationDeleteDialog({
  conversation,
  deleting,
  onCancel,
  onConfirm,
}) {
  const cancelButtonRef = useRef(null);
  const confirmButtonRef = useRef(null);

  useEffect(() => {
    if (conversation) cancelButtonRef.current?.focus();
  }, [conversation]);

  if (!conversation) return null;

  function handleKeyDown(event) {
    if (event.key === "Escape" && !deleting) {
      event.preventDefault();
      onCancel();
      return;
    }
    if (event.key !== "Tab") return;
    if (event.shiftKey && document.activeElement === cancelButtonRef.current) {
      event.preventDefault();
      confirmButtonRef.current?.focus();
    } else if (!event.shiftKey && document.activeElement === confirmButtonRef.current) {
      event.preventDefault();
      cancelButtonRef.current?.focus();
    }
  }

  return (
    <div
      className="fixed inset-0 z-[80] grid place-items-center bg-slate-950/40 p-4 backdrop-blur-sm"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !deleting) onCancel();
      }}
    >
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="delete-conversation-title"
        aria-describedby="delete-conversation-description"
        aria-busy={deleting}
        onKeyDown={handleKeyDown}
        className="w-full max-w-md animate-fade-up rounded-3xl border border-white/80 bg-white p-5 text-ink shadow-[0_24px_80px_rgba(15,23,42,.28)] sm:p-6"
      >
        <span className="grid h-11 w-11 place-items-center rounded-2xl bg-rose-50 text-rose-600">
          <Trash2 size={20} />
        </span>
        <h2 id="delete-conversation-title" className="mt-4 text-lg font-semibold text-navy-900">
          {deleting ? "Removing conversation…" : "Delete conversation?"}
        </h2>
        <p id="delete-conversation-description" className="mt-2 text-sm leading-6 text-muted">
          {deleting ? (
            "Please wait while this conversation is removed. Your indexed sources remain untouched."
          ) : (
            <>
              Permanently delete <span className="font-semibold text-ink">“{conversation.title}”</span>?
              Its messages can’t be recovered. Your indexed sources will remain untouched.
            </>
          )}
        </p>
        {deleting && (
          <div
            role="status"
            aria-live="polite"
            className="mt-4 flex items-center gap-3 rounded-2xl border border-indigo-100 bg-indigo-50/80 p-3"
          >
            <video
              aria-hidden="true"
              autoPlay
              muted
              loop
              playsInline
              preload="auto"
              className="h-20 w-36 shrink-0 rounded-xl bg-slate-950 object-cover shadow-sm"
            >
              <source src="/assets/ai-delete.mp4" type="video/mp4" />
            </video>
            <div className="min-w-0">
              <p className="text-sm font-semibold text-navy-900">AI cleanup in progress</p>
              <p className="mt-1 text-xs leading-5 text-muted">This only removes the selected chat.</p>
            </div>
          </div>
        )}
        <div className="mt-6 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <button
            ref={cancelButtonRef}
            type="button"
            disabled={deleting}
            onClick={onCancel}
            className="inline-flex min-h-10 items-center justify-center rounded-xl border border-line bg-white px-4 py-2 text-sm font-medium text-ink transition hover:bg-slate-50 disabled:opacity-60"
          >
            Cancel
          </button>
          <button
            ref={confirmButtonRef}
            type="button"
            disabled={deleting}
            onClick={onConfirm}
            className="inline-flex min-h-10 items-center justify-center gap-2 rounded-xl bg-rose-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-rose-700 disabled:cursor-wait disabled:opacity-70"
          >
            {deleting && <LoaderCircle size={16} className="animate-spin" />}
            {deleting ? "Deleting…" : "Delete conversation"}
          </button>
        </div>
      </section>
    </div>
  );
}

export default function App() {
  const [clientSession] = useState(getClientSession);
  const [status, setStatus] = useState(null);
  const [stats, setStats] = useState(null);
  const [sources, setSources] = useState({ indexed: [], uploads: [] });
  const [conversations, setConversations] = useState([]);
  const [projects, setProjects] = useState([]);
  const [projectDetail, setProjectDetail] = useState(null);
  const [activeProjectId, setActiveProjectId] = useState(null);
  const [imageStatus, setImageStatus] = useState(null);
  const [conversationId, setConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [selectedSourceIds, setSelectedSourceIds] = useState([]);
  const [webSearchEnabled, setWebSearchEnabled] = useState(false);
  const [composerValue, setComposerValue] = useState("");
  const [activeView, setActiveView] = useState("chat");
  const [workspaceLoading, setWorkspaceLoading] = useState(true);
  const [uploadsBusy, setUploadsBusy] = useState(false);
  const [indexingBusy, setIndexingBusy] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const [archivedVisible, setArchivedVisible] = useState(false);
  const [searchValue, setSearchValue] = useState("");
  const [introEnabled, setIntroEnabled] = useState(
    () => readPreference("rag-knowledge-assistant-intro", "true") === "true",
  );
  const [showIntro, setShowIntro] = useState(shouldShowIntro);
  const [enterToSend, setEnterToSend] = useState(
    () => readPreference("rag-knowledge-assistant-enter-to-send", "true") === "true",
  );
  const [theme, setTheme] = useState(
    () => readPreference("rag-knowledge-assistant-theme", "system"),
  );
  const [systemPrefersDark, setSystemPrefersDark] = useState(
    () => window.matchMedia("(prefers-color-scheme: dark)").matches,
  );
  const [notice, setNotice] = useState(null);
  const [conversationToDelete, setConversationToDelete] = useState(null);
  const [deletingConversation, setDeletingConversation] = useState(false);
  const chatEndRef = useRef(null);

  const refreshWorkspace = useCallback(async () => {
    setWorkspaceLoading(true);
    try {
      const [
        nextStatus,
        nextSources,
        nextConversations,
        nextProjects,
        nextImageStatus,
      ] = await Promise.all([
        api.getStatus(),
        api.getSources(clientSession),
        api.getConversations({ includeArchived: true }),
        api.getProjects(),
        api.getImageStatus(),
      ]);
      setStatus(nextStatus);
      setStats({
        document_count: nextSources.document_count,
        chunk_count: nextSources.chunk_count,
      });
      setSources(nextSources);
      setConversations(nextConversations.conversations);
      setProjects(nextProjects);
      setImageStatus(nextImageStatus);
      setNotice((current) =>
        current?.kind === "error" &&
        current.message.startsWith("The RAG backend could not be reached")
          ? null
          : current,
      );
    } catch (error) {
      setNotice({ kind: "error", message: error.message });
    } finally {
      setWorkspaceLoading(false);
    }
  }, [clientSession]);

  useEffect(() => {
    void refreshWorkspace();
  }, [refreshWorkspace]);

  useEffect(() => {
    if (notice?.kind !== "success") return undefined;
    const timer = window.setTimeout(() => {
      setNotice((current) => (current === notice ? null : current));
    }, 4000);
    return () => window.clearTimeout(timer);
  }, [notice]);

  useEffect(() => {
    const preference = window.matchMedia("(prefers-color-scheme: dark)");
    const updateSystemTheme = (event) => setSystemPrefersDark(event.matches);
    preference.addEventListener?.("change", updateSystemTheme);
    document.documentElement.dataset.theme =
      theme === "system" ? (systemPrefersDark ? "dark" : "light") : theme;
    try {
      window.localStorage.setItem("rag-knowledge-assistant-theme", theme);
    } catch {
      // Theme remains active for this page session when storage is unavailable.
    }
    return () => preference.removeEventListener?.("change", updateSystemTheme);
  }, [systemPrefersDark, theme]);

  useEffect(() => {
    if (messages.length === 0 && !generating) return;
    chatEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, generating]);

  function finishIntro() {
    try {
      window.sessionStorage.setItem(INTRO_SEEN_KEY, "true");
    } catch {
      // Intro state still clears for the current page when storage is unavailable.
    }
    setShowIntro(false);
  }

  function handleIntroPreference(enabled) {
    setIntroEnabled(enabled);
    try {
      window.localStorage.setItem("rag-knowledge-assistant-intro", String(enabled));
    } catch {
      // Keep the preference for the current page session.
    }
    if (!enabled) finishIntro();
  }

  function handleEnterPreference(enabled) {
    setEnterToSend(enabled);
    try {
      window.localStorage.setItem(
        "rag-knowledge-assistant-enter-to-send",
        String(enabled),
      );
    } catch {
      // Keep the preference for the current page session.
    }
  }

  async function handleUploadFiles(files) {
    setUploadsBusy(true);
    setNotice(null);
    try {
      const result = await api.uploadFiles(files, clientSession);
      const failedUploads = result.uploads.filter((item) => item.status === "Failed");
      await refreshWorkspace();
      if (failedUploads.length) {
        setSources((current) => ({
          ...current,
          uploads: [...current.uploads, ...failedUploads],
        }));
        setNotice({
          kind: "error",
          message: failedUploads.map((item) => `${item.name}: ${item.error}`).join(" "),
        });
      } else {
        setNotice({
          kind: "success",
          message: `${result.uploads.length} file${result.uploads.length === 1 ? "" : "s"} uploaded. Index selected sources to make them searchable.`,
        });
      }
    } catch (error) {
      setNotice({ kind: "error", message: error.message });
    } finally {
      setUploadsBusy(false);
    }
  }

  async function handleIndexSources(uploadRecords, urlInput, crawl, pageLimit) {
    const uploadIds = uploadRecords
      .filter((item) => item.status === "Uploaded" && item.upload_id)
      .map((item) => item.upload_id);
    const urls = urlInput
      .split(/\r?\n/)
      .map((url) => url.trim())
      .filter(Boolean);

    if (!uploadIds.length && !urls.length) {
      setNotice({
        kind: "error",
        message: "Choose an uploaded file or enter at least one website URL.",
      });
      return;
    }

    setIndexingBusy(true);
    setNotice(null);
    setSources((current) => ({
      ...current,
      uploads: current.uploads.map((item) =>
        uploadIds.includes(item.upload_id)
          ? { ...item, status: "Processing", error: null }
          : item,
      ),
    }));

    const outcomes = [];
    try {
      if (uploadIds.length) {
        const indexed = await api.indexUploads(uploadIds, clientSession);
        outcomes.push(...indexed.results);
      }
      if (urls.length) {
        const indexed = await api.indexUrls(urls, crawl, pageLimit);
        outcomes.push(...indexed.results);
      }
      const failures = outcomes.filter((item) => item.status === "Failed");
      const succeeded = outcomes.filter((item) => item.status === "Indexed");
      await refreshWorkspace();
      const failedUrls = failures
        .map((item) => item.source_name)
        .filter((sourceName) => urls.includes(sourceName));
      if (failures.length) {
        setNotice({
          kind: "error",
          message: failures.map((item) => `${item.source_name}: ${item.error}`).join(" "),
        });
      } else {
        const chunks = succeeded.reduce(
          (total, item) => total + (item.chunks_added || 0),
          0,
        );
        setNotice({
          kind: "success",
          message: `Indexing complete. ${chunks} new chunk${chunks === 1 ? "" : "s"} added across ${succeeded.length} source${succeeded.length === 1 ? "" : "s"}.`,
        });
      }
      return failedUrls;
    } catch (error) {
      setNotice({ kind: "error", message: error.message });
      await refreshWorkspace();
    } finally {
      setIndexingBusy(false);
    }
  }

  async function handleRemoveSource(source) {
    if (!window.confirm(`Permanently remove "${source.source_name}" and its indexed chunks?`)) {
      return;
    }
    try {
      const result = await api.removeSource(source.document_id);
      setSelectedSourceIds((current) =>
        current.filter((id) => id !== source.document_id),
      );
      await refreshWorkspace();
      setNotice({
        kind: "success",
        message: `Removed ${result.chunks_deleted} indexed chunk${result.chunks_deleted === 1 ? "" : "s"}.`,
      });
    } catch (error) {
      setNotice({ kind: "error", message: error.message });
    }
  }

  async function handleOpenProject(projectId) {
    if (!projectId) {
      setProjectDetail(null);
      setActiveProjectId(null);
      return;
    }
    try {
      const detail = await api.getProject(projectId);
      setProjectDetail(detail);
      setActiveProjectId(projectId);
      setActiveView("projects");
      setNotice(null);
    } catch (error) {
      setNotice({ kind: "error", message: error.message });
    }
  }

  async function refreshProject(projectId) {
    const detail = await api.getProject(projectId);
    setProjectDetail(detail);
    await refreshWorkspace();
  }

  async function handleCreateProject(name) {
    try {
      const project = await api.createProject(name);
      await refreshWorkspace();
      await handleOpenProject(project.id);
      setNotice({ kind: "success", message: `Created project “${project.name}”.` });
    } catch (error) {
      setNotice({ kind: "error", message: error.message });
    }
  }

  async function handleRenameProject(projectId, name) {
    try {
      await api.renameProject(projectId, name);
      await refreshProject(projectId);
      setNotice({ kind: "success", message: "Project renamed." });
    } catch (error) {
      setNotice({ kind: "error", message: error.message });
    }
  }

  async function handleDeleteProject(projectId) {
    try {
      await api.deleteProject(projectId);
      if (activeProjectId === projectId) {
        setProjectDetail(null);
        setActiveProjectId(null);
      }
      await refreshWorkspace();
      setNotice({
        kind: "success",
        message: "Project deleted. Indexed sources and saved conversations were kept.",
      });
    } catch (error) {
      setNotice({ kind: "error", message: error.message });
    }
  }

  async function handleAttachSource(projectId, documentId) {
    try {
      await api.addProjectSource(projectId, documentId);
      await refreshProject(projectId);
      setNotice({ kind: "success", message: "Source added to project." });
    } catch (error) {
      setNotice({ kind: "error", message: error.message });
    }
  }

  async function handleDetachSource(projectId, documentId) {
    if (!window.confirm("Remove this source from the project? The indexed source itself will be kept.")) {
      return;
    }
    try {
      await api.removeProjectSource(projectId, documentId);
      await refreshProject(projectId);
      setNotice({ kind: "success", message: "Source removed from this project." });
    } catch (error) {
      setNotice({ kind: "error", message: error.message });
    }
  }

  async function handleOpenConversation(id) {
    try {
      const conversation = await api.getConversation(id);
      setConversationId(conversation.id);
      setMessages(conversation.messages);
      setActiveProjectId(conversation.project_id || null);
      setSelectedSourceIds([]);
      setActiveView("chat");
      setNotice(null);
      if (conversation.project_id) {
        const detail = await api.getProject(conversation.project_id);
        setProjectDetail(detail);
      }
    } catch (error) {
      setNotice({ kind: "error", message: error.message });
    }
  }

  function handleNewConversation(projectId = null) {
    setConversationId(null);
    setMessages([]);
    setSelectedSourceIds([]);
    setActiveProjectId(projectId);
    setActiveView("chat");
    setNotice(null);
  }

  function handleNavigate(view) {
    if (view === "chat" && activeProjectId) {
      handleNewConversation();
      return;
    }
    if (view === "projects") {
      setProjectDetail(null);
      setActiveProjectId(null);
    }
    setActiveView(view);
  }

  async function handleRenameConversation(conversation) {
    const title = window.prompt("Rename conversation", conversation.title)?.trim();
    if (!title || title === conversation.title) return;
    try {
      await api.updateConversation(conversation.id, { title });
      await refreshWorkspace();
      setNotice({ kind: "success", message: "Conversation renamed." });
    } catch (error) {
      setNotice({ kind: "error", message: error.message });
    }
  }

  async function handleArchiveConversation(conversation) {
    try {
      await api.updateConversation(conversation.id, {
        archived: !conversation.archived,
      });
      await refreshWorkspace();
      setNotice({
        kind: "success",
        message: conversation.archived ? "Conversation restored." : "Conversation archived.",
      });
    } catch (error) {
      setNotice({ kind: "error", message: error.message });
    }
  }

  function handleDeleteConversation(conversation) {
    setConversationToDelete(conversation);
  }

  async function confirmDeleteConversation() {
    const conversation = conversationToDelete;
    if (!conversation || deletingConversation) return;
    setDeletingConversation(true);
    try {
      await Promise.all([
        api.deleteConversation(conversation.id),
        new Promise((resolve) => window.setTimeout(resolve, 700)),
      ]);
      if (conversationId === conversation.id) handleNewConversation();
      setConversationToDelete(null);
      await refreshWorkspace();
      setNotice({ kind: "success", message: "Conversation deleted." });
    } catch (error) {
      setConversationToDelete(null);
      setNotice({ kind: "error", message: error.message });
    } finally {
      setDeletingConversation(false);
    }
  }

  async function handleDeleteAllChats() {
    if (!window.confirm("Delete all saved chats? Projects, indexed sources, and ChromaDB data will be kept.")) {
      return;
    }
    try {
      const result = await api.deleteAllConversations();
      handleNewConversation();
      await refreshWorkspace();
      setNotice({
        kind: "success",
        message: `${result.conversations_deleted} chat${result.conversations_deleted === 1 ? "" : "s"} deleted. Projects and indexed sources were kept.`,
      });
    } catch (error) {
      setNotice({ kind: "error", message: error.message });
    }
  }

  async function handleCopyAnswer(content) {
    try {
      await navigator.clipboard.writeText(content);
      setNotice({ kind: "success", message: "Answer copied to clipboard." });
    } catch {
      setNotice({ kind: "error", message: "The answer could not be copied from this browser." });
    }
  }

  async function handleSend(
    question,
    { regenerate = false, useWebSearch = webSearchEnabled } = {},
  ) {
    const normalizedQuestion = question.trim();
    if (!normalizedQuestion || generating) return;
    if (activeProjectId && !projectDetail) {
      setNotice({ kind: "error", message: "The selected project is still loading." });
      return;
    }

    const pendingMessages = regenerate
      ? messages
      : [...messages, { role: "user", content: normalizedQuestion }];
    if (!regenerate) setMessages(pendingMessages);
    setGenerating(true);
    setNotice(null);
    try {
      const sourceIds = activeProjectId
        ? projectDetail.sources.map((source) => source.document_id)
        : selectedSourceIds;
      const result = await api.chat(
        normalizedQuestion,
        conversationId,
        sourceIds,
        activeProjectId,
        regenerate,
        useWebSearch,
      );
      setConversationId(result.conversation_id);
      const assistantMessage = {
        role: "assistant",
        content: result.answer,
        citations: result.citations,
        sources: result.sources,
        citation_warning: result.citation_warning,
        web_search_warning: result.web_search_warning,
        web_sources: result.web_sources,
      };
      setMessages((current) =>
        regenerate
          ? current.map((message, index) =>
              index === current.length - 1 ? assistantMessage : message,
            )
          : [...pendingMessages, assistantMessage],
      );
    } catch (error) {
      if (!regenerate) {
        setMessages([
          ...pendingMessages,
          { role: "assistant", content: error.message, error: true },
        ]);
      }
      setNotice({ kind: "error", message: error.message });
    } finally {
      setGenerating(false);
    }
    try {
      const [nextStatus, nextConversations] = await Promise.all([
        api.getStatus(),
        api.getConversations({ includeArchived: true }),
      ]);
      setStatus(nextStatus);
      setConversations(nextConversations.conversations);
      if (activeProjectId) {
        const detail = await api.getProject(activeProjectId);
        setProjectDetail(detail);
      }
    } catch {
      // Keep the completed answer visible if a secondary refresh fails.
    }
  }

  function toggleSource(documentId) {
    setSelectedSourceIds((current) =>
      current.includes(documentId)
        ? current.filter((id) => id !== documentId)
        : [...current, documentId],
    );
  }

  const activeProject = projects.find((project) => project.id === activeProjectId);
  const effectiveTheme =
    theme === "system" ? (systemPrefersDark ? "dark" : "light") : theme;
  const rootClass = `app-shell theme-${effectiveTheme} flex h-[100dvh] flex-col overflow-hidden bg-canvas`;

  return (
    <div className={rootClass}>
      <Header
        geminiStatus={status?.gemini_status}
        onOpenSidebar={() => {
          if (window.matchMedia("(min-width: 1024px)").matches) {
            setSidebarCollapsed((current) => !current);
          } else {
            setMobileSidebarOpen(true);
          }
        }}
      />
      <div className="flex min-h-0 flex-1">
        <Sidebar
          collapsed={sidebarCollapsed}
          isMobileOpen={mobileSidebarOpen}
          onClose={() => setMobileSidebarOpen(false)}
          activeView={activeView}
          onNavigate={handleNavigate}
          onToggleCollapse={() => setSidebarCollapsed((current) => !current)}
          conversations={conversations}
          conversationId={conversationId}
          onOpenConversation={handleOpenConversation}
          onNewConversation={() => handleNewConversation()}
          onRenameConversation={handleRenameConversation}
          onArchiveConversation={handleArchiveConversation}
          onDeleteConversation={handleDeleteConversation}
          archivedVisible={archivedVisible}
          onToggleArchived={() => setArchivedVisible((current) => !current)}
          searchValue={searchValue}
          onSearchChange={setSearchValue}
        />
        <div className="flex min-h-0 min-w-0 flex-1 flex-col">
          {notice && (
            <div className="px-3 pt-3 sm:px-5 lg:px-7">
              <WorkspaceNotice notice={notice} onDismiss={() => setNotice(null)} />
            </div>
          )}
          {workspaceLoading && !stats && activeView === "chat" && (
            <div role="status" className="mx-4 mt-4 flex items-center gap-2 rounded-xl border border-blue-100 bg-white px-3.5 py-3 text-sm text-slate-600">
              <LoaderCircle size={16} className="animate-spin text-brand-500" />
              Connecting to your local knowledge index...
            </div>
          )}
          <main className="min-h-0 min-w-0 flex-1 overflow-y-auto">
            {activeView === "chat" && (
              <div className="mx-auto max-w-[1480px] px-3 py-4 pb-6 sm:px-5 sm:py-5 sm:pb-7 lg:px-7">
                {messages.length === 0 && (
                  <Dashboard
                    stats={stats}
                    vectorStatus={status?.vector_database_status}
                    onSuggest={handleSend}
                    projectName={activeProject?.name}
                  />
                )}
                {messages.length > 0 && (
                  <section
                    aria-label="Conversation"
                    className="min-h-32 space-y-4 rounded-2xl border border-slate-200/80 bg-white/90 p-3 shadow-[0_8px_28px_rgba(47,64,111,.06)] sm:p-4"
                  >
                    <Suspense
                      fallback={<p className="px-2 py-2 text-sm text-muted" role="status">Loading conversation…</p>}
                    >
                      {messages.map((message, index) => {
                        const latestAssistant =
                          message.role === "assistant" &&
                          index === messages.length - 1 &&
                          !message.error;
                        const previousUser = messages[index - 1];
                        return (
                          <ChatMessage
                            key={`${conversationId || "new"}-${index}-${message.role}`}
                            citationAnchorPrefix={`${conversationId || "new"}-${index}`}
                            message={message}
                            onCopy={handleCopyAnswer}
                            onRegenerate={() => {
                              if (previousUser?.role === "user") {
                                void handleSend(previousUser.content, { regenerate: true });
                              }
                            }}
                            canRegenerate={latestAssistant && previousUser?.role === "user"}
                            generating={generating}
                          />
                        );
                      })}
                    </Suspense>
                    {generating && (
                      <ThinkingIndicator />
                    )}
                    <div ref={chatEndRef} />
                  </section>
                )}
              </div>
            )}
            {activeView === "library" && (
              <LibraryWorkspace
                sources={sources.indexed}
                uploads={sources.uploads}
                stats={stats}
                selectedSourceIds={selectedSourceIds}
                onToggleSource={toggleSource}
                onUploadFiles={handleUploadFiles}
                onIndexSources={handleIndexSources}
                onRemoveSource={handleRemoveSource}
                uploadsBusy={uploadsBusy}
                indexingBusy={indexingBusy}
                onRefresh={refreshWorkspace}
                loading={workspaceLoading}
              />
            )}
            {activeView === "projects" && (
              <ProjectsWorkspace
                projects={projects}
                project={projectDetail}
                sources={sources.indexed}
                loading={workspaceLoading}
                onOpenProject={handleOpenProject}
                onCreateProject={handleCreateProject}
                onRenameProject={handleRenameProject}
                onDeleteProject={handleDeleteProject}
                onAttachSource={handleAttachSource}
                onDetachSource={handleDetachSource}
                onStartConversation={handleNewConversation}
                onOpenConversation={handleOpenConversation}
              />
            )}
            {activeView === "image-studio" && (
              <ImageStudio imageStatus={imageStatus} sources={sources.indexed} />
            )}
            {activeView === "settings" && (
              <SettingsPage
                introEnabled={introEnabled}
                onIntroChange={handleIntroPreference}
                enterToSend={enterToSend}
                onEnterToSendChange={handleEnterPreference}
                theme={theme}
                onThemeChange={setTheme}
                onDeleteAllChats={handleDeleteAllChats}
                geminiStatus={status?.gemini_status || "Checking"}
                vectorStatus={status?.vector_database_status || "Checking"}
                imageStatus={imageStatus}
              />
            )}
          </main>
          {activeView === "chat" && (
            <ChatComposer
              value={composerValue}
              onChange={setComposerValue}
              onSubmit={handleSend}
              disabled={generating}
              enterToSend={enterToSend}
              webSearchEnabled={webSearchEnabled}
              onWebSearchChange={setWebSearchEnabled}
              webSearchConfigured={status?.tavily_configured || false}
            />
          )}
          {activeView === "chat" && (
            <FloatingAssistant
              selectedSourceIds={selectedSourceIds}
              enterToSend={enterToSend}
              webSearchConfigured={status?.tavily_configured || false}
              onNotice={(message) => setNotice({ kind: "error", message })}
              onConversationSaved={refreshWorkspace}
            />
          )}
        </div>
      </div>
      <ConversationDeleteDialog
        conversation={conversationToDelete}
        deleting={deletingConversation}
        onCancel={() => setConversationToDelete(null)}
        onConfirm={confirmDeleteConversation}
      />
      {introEnabled && showIntro && <IntroScreen onSkip={finishIntro} />}
    </div>
  );
}
