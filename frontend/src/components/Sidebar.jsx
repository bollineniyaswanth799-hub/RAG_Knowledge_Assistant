import { useMemo, useRef } from "react";
import {
  Archive,
  Bot,
  BrainCircuit,
  FileImage,
  FolderKanban,
  LibraryBig,
  MessageSquarePlus,
  MoreHorizontal,
  PanelLeftClose,
  PanelLeftOpen,
  Pencil,
  Search,
  Settings2,
  Trash2,
  X,
} from "lucide-react";

function ConversationActions({ conversation, onRename, onArchive, onDelete }) {
  function runAction(event, action) {
    event.preventDefault();
    const menu = event.currentTarget.closest("details");
    if (menu) menu.open = false;
    action(conversation);
  }

  return (
    <details className="relative shrink-0">
      <summary
        aria-label={`Actions for ${conversation.title}`}
        className="grid h-7 w-7 cursor-pointer list-none place-items-center rounded-lg text-slate-400 opacity-100 transition hover:bg-white/80 hover:text-slate-700 sm:opacity-0 sm:group-hover:opacity-100 [&::-webkit-details-marker]:hidden"
      >
        <MoreHorizontal size={16} />
      </summary>
      <div className="sidebar-conversation-menu absolute right-0 top-8 z-30 w-40 rounded-xl border border-white/80 bg-white/95 p-1.5 shadow-panel backdrop-blur-xl">
        <button
          type="button"
          onClick={(event) => runAction(event, onRename)}
          className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-left text-xs text-slate-700 hover:bg-blue-50"
        >
          <Pencil size={14} /> Rename
        </button>
        <button
          type="button"
          onClick={(event) => runAction(event, onArchive)}
          className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-left text-xs text-slate-700 hover:bg-blue-50"
        >
          <Archive size={14} /> {conversation.archived ? "Restore" : "Archive"}
        </button>
        <button
          type="button"
          onClick={(event) => runAction(event, onDelete)}
          className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-left text-xs text-rose-600 hover:bg-rose-50"
        >
          <Trash2 size={14} /> Delete
        </button>
      </div>
    </details>
  );
}

export default function Sidebar({
  collapsed,
  isMobileOpen,
  onClose,
  activeView,
  onNavigate,
  onToggleCollapse,
  conversations,
  conversationId,
  onOpenConversation,
  onNewConversation,
  onRenameConversation,
  onArchiveConversation,
  onDeleteConversation,
  archivedVisible,
  onToggleArchived,
  searchValue,
  onSearchChange,
}) {
  const searchRef = useRef(null);
  const compact = collapsed && !isMobileOpen;
  const visibleConversations = useMemo(() => {
    const search = searchValue.trim().toLocaleLowerCase();
    return conversations.filter((conversation) => {
      if (Boolean(conversation.archived) !== archivedVisible) return false;
      return !search || conversation.title.toLocaleLowerCase().includes(search);
    });
  }, [archivedVisible, conversations, searchValue]);

  function goTo(view) {
    onNavigate(view);
    onClose();
  }

  function navButton(label, view, Icon, onClick) {
    const active = activeView === view;
    return (
      <button
        key={`${label}-${view}`}
        type="button"
        title={compact ? label : undefined}
        aria-current={active ? "page" : undefined}
        onClick={() => {
          onClick?.();
          goTo(view);
        }}
        className={`sidebar-nav-item group relative flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-medium transition duration-200 ${
          active
          ? "sidebar-nav-active bg-[#eaf0ff] font-semibold text-[#214d92] shadow-[0_4px_12px_rgba(54,85,145,.08)]"
            : "text-slate-700 hover:bg-white hover:text-slate-900"
        } ${compact ? "justify-center px-0" : ""}`}
      >
        {active && <span className="absolute bottom-2 left-0 top-2 w-[3px] rounded-r bg-gradient-to-b from-blue-400 to-violet-400" />}
        <Icon size={18} className="shrink-0 transition-transform duration-200 group-hover:scale-105" />
        {!compact && <span className="truncate">{label}</span>}
      </button>
    );
  }

  const panel = (
    <aside
      className={`workspace-sidebar flex h-full shrink-0 flex-col border-r border-slate-200/80 bg-white/90 backdrop-blur-2xl transition-[width] duration-300 ease-out ${
        compact ? "w-[min(88vw,300px)] lg:w-[76px]" : "w-[min(88vw,320px)] lg:w-[280px]"
      }`}
    >
      <div className={`flex items-center border-b border-slate-200/70 py-3.5 ${compact ? "justify-center px-2" : "justify-between px-4"}`}>
        <div className={`flex min-w-0 items-center ${compact ? "" : "gap-3"}`}>
          <span className="grid h-10 w-10 shrink-0 place-items-center rounded-2xl border border-white/90 bg-gradient-to-br from-blue-100 via-violet-100 to-cyan-100 text-brand-600 shadow-sm">
            <BrainCircuit size={25} strokeWidth={1.7} className="animated-brain" />
          </span>
          {!compact && (
            <div className="min-w-0">
              <p className="truncate text-sm font-bold text-[#233454]">AI Knowledge Assistant</p>
              <p className="mt-0.5 text-[11px] text-slate-600">Knowledge, connected</p>
            </div>
          )}
        </div>
        {!compact && (
          <button
            type="button"
            className="grid h-8 w-8 place-items-center rounded-lg text-slate-500 transition hover:bg-white/80 lg:hidden"
            onClick={onClose}
            aria-label="Close sidebar"
          >
            <X size={18} />
          </button>
        )}
      </div>

      <div className={`flex-1 space-y-3 overflow-y-auto py-3 ${compact ? "px-2" : "px-3"}`}>
        <button
          type="button"
          title={compact ? "New Chat" : undefined}
          onClick={() => {
            onNewConversation();
            goTo("chat");
          }}
          className={`sidebar-new-chat flex w-full items-center gap-2 rounded-xl border border-white/90 bg-gradient-to-r from-blue-100/80 via-violet-100/70 to-cyan-100/70 px-3 py-2.5 text-sm font-semibold text-[#3d5793] shadow-sm transition hover:-translate-y-0.5 hover:shadow-soft ${
            compact ? "justify-center px-0" : "justify-center"
          }`}
        >
          <MessageSquarePlus size={17} />
          {!compact && "New Chat"}
        </button>

        <nav aria-label="Main navigation" className="space-y-1">
          <button
            type="button"
            title={compact ? "Search" : undefined}
            onClick={() => {
              if (compact) onToggleCollapse();
              else searchRef.current?.focus();
              onNavigate("chat");
            }}
            className={`sidebar-nav-item group flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-medium text-slate-700 transition hover:bg-white hover:text-slate-900 ${
              compact ? "justify-center px-0" : ""
            }`}
          >
            <Search size={18} className="shrink-0 transition-transform group-hover:scale-105" />
            {!compact && <span className="truncate">Search</span>}
          </button>
          {navButton("Library", "library", LibraryBig)}
          {navButton("My AI Assistant", "chat", Bot)}
          {navButton("Projects", "projects", FolderKanban)}
          {navButton("Image Studio", "image-studio", FileImage)}
          {navButton("Settings", "settings", Settings2)}
        </nav>

        {!compact && (
          <section aria-labelledby="recent-conversations-heading" className="pt-1">
            <div className="mb-2 flex items-center justify-between px-1">
              <h2
                id="recent-conversations-heading"
                className="text-[11px] font-bold uppercase tracking-[0.12em] text-slate-600"
              >
                {archivedVisible ? "Archived chats" : "Recent conversations"}
              </h2>
              <span className="text-[11px] font-medium text-slate-600">{visibleConversations.length}</span>
            </div>
            <label className="relative mb-2 block">
              <Search size={14} className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                ref={searchRef}
                value={searchValue}
                onChange={(event) => onSearchChange(event.target.value)}
                placeholder="Search conversations"
                aria-label="Search conversations"
                className="w-full rounded-lg border border-slate-200 bg-white py-2.5 pl-8 pr-2 text-xs text-slate-800 outline-none transition placeholder:text-slate-500 focus:border-blue-300 focus:bg-white"
              />
            </label>
            {visibleConversations.length ? (
              <div className="space-y-0.5">
                {visibleConversations.map((conversation) => (
                  <div
                    key={conversation.id}
                    className={`group flex items-center gap-1 rounded-xl px-1 transition ${
                      conversation.id === conversationId
                        ? "sidebar-conversation-active bg-[#edf2ff] text-[#214d92] shadow-sm"
                          : "text-slate-700 hover:bg-white"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => {
                        onOpenConversation(conversation.id);
                        onClose();
                      }}
                      className="flex min-w-0 flex-1 items-center gap-2.5 px-2 py-2 text-left text-[13px] font-medium"
                      aria-current={conversation.id === conversationId ? "true" : undefined}
                    >
                      <MessageSquarePlus size={14} className="shrink-0" />
                      <span className="truncate">{conversation.title}</span>
                    </button>
                    <ConversationActions
                      conversation={conversation}
                      onRename={onRenameConversation}
                      onArchive={onArchiveConversation}
                      onDelete={onDeleteConversation}
                    />
                  </div>
                ))}
              </div>
            ) : (
              <p className="rounded-lg px-2 py-2 text-xs text-slate-600">
                {searchValue ? "No conversations match your search." : "No conversations here yet."}
              </p>
            )}
            <button
              type="button"
              onClick={onToggleArchived}
              className="mt-2 flex w-full items-center gap-2 rounded-lg px-2 py-2 text-left text-xs font-medium text-slate-600 transition hover:bg-white hover:text-slate-900"
            >
              <Archive size={14} />
              {archivedVisible ? "Back to recent chats" : "View archived chats"}
            </button>
          </section>
        )}

      </div>

      <div className={`border-t border-slate-200/70 py-3 ${compact ? "flex justify-center px-2" : "px-3"}`}>
        {compact ? (
          <button
            type="button"
            title="Expand sidebar"
            aria-label="Expand sidebar"
            onClick={onToggleCollapse}
            className="grid h-9 w-9 place-items-center rounded-xl text-slate-500 transition hover:bg-white/80"
          >
            <PanelLeftOpen size={17} />
          </button>
        ) : (
          <div className="flex items-center justify-between gap-2 px-1">
            <div className="flex min-w-0 items-center gap-2 text-[11px] text-slate-600">
              <span className="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-gradient-to-br from-blue-100 to-violet-100 text-brand-600">
                <BrainCircuit size={15} />
              </span>
              <span className="truncate">Your private knowledge space</span>
            </div>
            <button
              type="button"
              title="Collapse sidebar"
              aria-label="Collapse sidebar"
              onClick={onToggleCollapse}
              className="hidden h-8 w-8 shrink-0 place-items-center rounded-lg text-slate-500 transition hover:bg-white/80 lg:grid"
            >
              <PanelLeftClose size={16} />
            </button>
          </div>
        )}
      </div>
    </aside>
  );

  return (
    <>
      <div className="hidden h-full lg:block">{panel}</div>
      {isMobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button
            type="button"
            className="absolute inset-0 bg-slate-900/20 backdrop-blur-[2px]"
            aria-label="Close application sidebar"
            onClick={onClose}
          />
          <div className="relative h-full shadow-panel">{panel}</div>
        </div>
      )}
    </>
  );
}
