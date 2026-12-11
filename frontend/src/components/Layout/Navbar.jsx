import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Menu, Upload, MessageSquare, Sun, Moon } from 'lucide-react';
import { useApp } from '../../context/AppContext';

const PAGE_TITLES = {
  '/': 'Overview',
  '/documents': 'Documents',
  '/chat': 'AI Chat',
  '/graph': 'Knowledge Graph',
  '/evolution': 'Knowledge Evolution',
  '/trust': 'Trust Evaluation',
  '/analytics': 'Knowledge Insights',
  '/settings': 'Preferences',
  '/about': 'About',
};

export const Navbar = ({ setMobileOpen }) => {
  const navigate = useNavigate();
  const location = useLocation();
  const { theme, toggleTheme } = useApp();
  const currentPage = PAGE_TITLES[location.pathname] || 'Workspace';

  return (
    <header className="sticky top-0 z-30 h-16 bg-[var(--bg-main)]/95 backdrop-blur-md border-b border-[var(--border-color)] px-4 sm:px-6 flex items-center justify-between">
      {/* Mobile Toggle & Page Title */}
      <div className="flex items-center gap-3">
        <button
          onClick={() => setMobileOpen(true)}
          className="p-2 rounded-lg text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)] lg:hidden"
          aria-label="Open Mobile Menu"
        >
          <Menu className="w-5 h-5" />
        </button>

        <div className="flex items-center gap-2 text-xs">
          <span className="hidden sm:inline font-semibold text-[var(--text-primary)]">
            Adaptive Living GraphRAG
          </span>
          <span className="hidden sm:inline text-[var(--text-muted)]">/</span>
          <span className="text-[var(--accent-primary)] font-semibold">{currentPage}</span>
        </div>
      </div>

      {/* Quick Feature Shortcuts + Theme Switch */}
      <div className="flex items-center gap-2.5">
        <button
          type="button"
          onClick={toggleTheme}
          className="p-2 rounded-xl btn-secondary text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
          title={theme === 'light' ? 'Switch to dark mode' : 'Switch to light mode'}
          aria-label="Toggle theme"
        >
          {theme === 'light' ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4" />}
        </button>

        <button
          onClick={() => navigate('/documents')}
          className="px-3 py-1.5 rounded-xl btn-secondary text-xs font-semibold flex items-center gap-1.5"
        >
          <Upload className="w-3.5 h-3.5 text-[var(--accent-primary)]" />
          <span className="hidden sm:inline">Upload Document</span>
        </button>

        <button
          onClick={() => navigate('/chat')}
          className="px-3.5 py-1.5 rounded-xl btn-primary text-xs font-semibold flex items-center gap-1.5 shadow-xs"
        >
          <MessageSquare className="w-3.5 h-3.5" />
          <span>Ask AI</span>
        </button>
      </div>
    </header>
  );
};
