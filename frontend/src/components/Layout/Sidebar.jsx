import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  FileText,
  MessageSquare,
  Network,
  ShieldCheck,
  BarChart3,
  Settings as SettingsIcon,
  Info,
  Brain,
  X,
  GitMerge,
  Plus,
  Trash2,
} from 'lucide-react';
import { useApp } from '../../context/AppContext';

const navigationItems = [
  { name: 'Dashboard', path: '/', icon: LayoutDashboard },
  { name: 'AI Chat', path: '/chat', icon: MessageSquare },
  { name: 'Documents', path: '/documents', icon: FileText },
  { name: 'Knowledge Graph', path: '/graph', icon: Network },
  { name: 'Knowledge Evolution', path: '/evolution', icon: GitMerge },
  { name: 'Trust Evaluation', path: '/trust', icon: ShieldCheck },
  { name: 'Knowledge Insights', path: '/analytics', icon: BarChart3 },
  { name: 'Preferences', path: '/settings', icon: SettingsIcon },
  { name: 'About Project', path: '/about', icon: Info },
];

export const Sidebar = ({ mobileOpen, setMobileOpen }) => {
  const navigate = useNavigate();
  const {
    sessions,
    activeSessionId,
    startNewSession,
    loadSession,
    removeSession,
  } = useApp();

  const handleNewChat = () => {
    startNewSession();
    navigate('/chat');
    setMobileOpen(false);
  };

  const handleSelectSession = async (sessionId) => {
    await loadSession(sessionId);
    navigate('/chat');
    setMobileOpen(false);
  };

  return (
    <>
      {/* Mobile Backdrop */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-gray-900/35 backdrop-blur-xs lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      <aside
        className={`fixed top-0 bottom-0 left-0 z-50 w-64 bg-[var(--bg-sidebar)] border-r border-[var(--border-color)] transition-transform duration-300 ease-in-out flex flex-col ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        {/* Brand Header */}
        <div className="flex items-center justify-between h-16 px-4 border-b border-[var(--border-color)]">
          <div className="flex items-center gap-2.5">
            <div className="flex items-center justify-center w-9 h-9 rounded-xl bg-[var(--accent-primary)] text-white shadow-sm">
              <Brain className="w-5 h-5" />
            </div>
            <div>
              <h1 className="font-bold text-sm text-[var(--text-primary)] tracking-tight leading-none">
                Living GraphRAG
              </h1>
              <p className="text-[11px] text-[var(--text-secondary)] mt-1 font-medium">
                Research Assistant
              </p>
            </div>
          </div>
          <button
            onClick={() => setMobileOpen(false)}
            className="p-1.5 rounded-lg text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)] lg:hidden"
            aria-label="Close Navigation Menu"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* New Chat Action */}
        <div className="px-3 pt-3 pb-2">
          <button
            onClick={handleNewChat}
            className="w-full py-2.5 px-3 rounded-xl btn-primary text-xs font-semibold flex items-center justify-center gap-2 shadow-xs"
          >
            <Plus className="w-4 h-4" />
            <span>New Chat</span>
          </button>
        </div>

        {/* Navigation + Recent Chat Sessions */}
        <nav className="flex-1 py-2 px-3 space-y-1 overflow-y-auto">
          <div className="px-2.5 pb-1.5 pt-1 text-[10px] font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
            Workspace
          </div>
          {navigationItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `group flex items-center gap-3 px-3 py-2 rounded-xl text-sm font-medium transition-all duration-150 ${
                    isActive
                      ? 'bg-[var(--bg-card)] text-[var(--accent-primary)] border border-[var(--border-color)] shadow-xs font-semibold'
                      : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-card)]/70 border border-transparent'
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    <Icon
                      className={`w-4 h-4 shrink-0 ${
                        isActive ? 'text-[var(--accent-primary)]' : 'text-[var(--text-secondary)] group-hover:text-[var(--text-primary)]'
                      }`}
                    />
                    <span className="flex-1 truncate">{item.name}</span>
                  </>
                )}
              </NavLink>
            );
          })}

          {/* Saved Conversation Sessions */}
          {sessions.length > 0 && (
            <div className="pt-4 mt-3 border-t border-[var(--border-color)] space-y-1">
              <div className="px-2.5 pb-1 text-[10px] font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
                Recent Chats
              </div>
              {sessions.slice(0, 6).map((session) => {
                const isCurrent = session.session_id === activeSessionId;
                return (
                  <div
                    key={session.session_id}
                    className={`group flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs cursor-pointer transition-colors ${
                      isCurrent
                        ? 'bg-[var(--bg-card)] text-[var(--text-primary)] font-semibold border border-[var(--border-color)]'
                        : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-card)]/70'
                    }`}
                    onClick={() => handleSelectSession(session.session_id)}
                  >
                    <MessageSquare className="w-3.5 h-3.5 shrink-0 text-[var(--text-secondary)]" />
                    <span className="flex-1 truncate">{session.title || 'Conversation'}</span>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        removeSession(session.session_id);
                      }}
                      className="opacity-0 group-hover:opacity-100 p-1 rounded hover:text-red-600 transition-opacity"
                      title="Delete Chat"
                      aria-label="Delete Chat"
                    >
                      <Trash2 className="w-3 h-3" />
                    </button>
                  </div>
                );
              })}
            </div>
          )}
        </nav>

        <div className="p-3 border-t border-[var(--border-color)] text-[11px] text-[var(--text-secondary)]">
          Trust-Aware GraphRAG Workspace
        </div>
      </aside>
    </>
  );
};
