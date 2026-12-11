import React, { useState } from 'react';
import { Sidebar } from './Sidebar';
import { Navbar } from './Navbar';

export const Layout = ({ children }) => {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="min-h-screen bg-[var(--bg-main)] text-[var(--text-primary)] font-sans selection:bg-blue-100 selection:text-blue-900">
      <div className="flex min-h-screen">
        <Sidebar mobileOpen={mobileOpen} setMobileOpen={setMobileOpen} />

        <div className="flex-1 flex flex-col min-w-0 lg:pl-64 bg-[var(--bg-secondary)]">
          <Navbar setMobileOpen={setMobileOpen} />

          <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
            {children}
          </main>

          <footer className="py-4 px-6 border-t border-[var(--border-color)] bg-[var(--bg-main)] text-center text-xs text-[var(--text-secondary)]">
            Adaptive Living GraphRAG &copy; 2026 &mdash; Trust-Aware Dynamic Knowledge Evolution Framework
          </footer>
        </div>
      </div>
    </div>
  );
};
