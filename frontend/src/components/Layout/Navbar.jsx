import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Menu, Upload, MessageSquare } from 'lucide-react';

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
  const currentPage = PAGE_TITLES[location.pathname] || 'Workspace';

  return (
    <header className="sticky top-0 z-30 h-16 bg-[#0B0F17]/85 backdrop-blur-md border-b border-slate-800/80 px-4 sm:px-6 flex items-center justify-between">
      {/* Mobile Toggle & Page Title */}
      <div className="flex items-center gap-3">
        <button
          onClick={() => setMobileOpen(true)}
          className="p-2 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 lg:hidden"
          aria-label="Open Mobile Menu"
        >
          <Menu className="w-5 h-5" />
        </button>

        <div className="flex items-center gap-2 text-xs">
          <span className="hidden sm:inline font-semibold text-slate-200">
            Adaptive Living GraphRAG
          </span>
          <span className="hidden sm:inline text-slate-600">/</span>
          <span className="text-cyan-400 font-semibold">{currentPage}</span>
        </div>
      </div>

      {/* Quick Feature Shortcuts */}
      <div className="flex items-center gap-2.5">
        <button
          onClick={() => navigate('/documents')}
          className="px-3 py-1.5 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-200 text-xs font-semibold flex items-center gap-1.5 transition-colors"
        >
          <Upload className="w-3.5 h-3.5 text-cyan-400" />
          <span className="hidden sm:inline">Upload Document</span>
        </button>

        <button
          onClick={() => navigate('/chat')}
          className="px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-indigo-600 to-cyan-600 hover:from-indigo-500 hover:to-cyan-500 text-white text-xs font-semibold flex items-center gap-1.5 shadow-md shadow-indigo-500/20 transition-all"
        >
          <MessageSquare className="w-3.5 h-3.5" />
          <span>Ask AI</span>
        </button>
      </div>
    </header>
  );
};
