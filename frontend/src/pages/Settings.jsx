import React from 'react';
import { Settings as SettingsIcon, Sliders, Cpu, Sun, Moon } from 'lucide-react';
import { useApp } from '../context/AppContext';

export const Settings = () => {
  const { settings, setSettings, theme, setTheme } = useApp();

  return (
    <div className="space-y-8 max-w-4xl mx-auto">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-extrabold text-[var(--text-primary)] tracking-tight flex items-center gap-2">
          <SettingsIcon className="w-6 h-6 text-[var(--accent-primary)]" />
          Search &amp; Display Preferences
        </h2>
        <p className="text-xs text-[var(--text-secondary)] mt-1">
          Adjust theme appearance, how many evidence passages are retrieved, and how semantic and graph signals are balanced in AI Chat.
        </p>
      </div>

      <div className="space-y-6">
        {/* Theme Selector */}
        <div className="glass-panel p-6 rounded-2xl space-y-4">
          <h3 className="font-bold text-sm text-[var(--text-primary)] flex items-center gap-2 pb-3 border-b border-[var(--border-color)]">
            {theme === 'light' ? (
              <Sun className="w-4 h-4 text-[var(--accent-primary)]" />
            ) : (
              <Moon className="w-4 h-4 text-[var(--accent-primary)]" />
            )}
            Appearance Theme
          </h3>

          <div className="flex flex-wrap gap-3 text-xs">
            <button
              type="button"
              onClick={() => setTheme('light')}
              className={`px-4 py-2.5 rounded-xl font-semibold flex items-center gap-2 ${
                theme === 'light' ? 'btn-primary' : 'btn-secondary'
              }`}
            >
              <Sun className="w-4 h-4" />
              Light Theme (Default)
            </button>
            <button
              type="button"
              onClick={() => setTheme('dark')}
              className={`px-4 py-2.5 rounded-xl font-semibold flex items-center gap-2 ${
                theme === 'dark' ? 'btn-primary' : 'btn-secondary'
              }`}
            >
              <Moon className="w-4 h-4" />
              Dark Theme
            </button>
          </div>
        </div>

        {/* Retrieval Parameters */}
        <div className="glass-panel p-6 rounded-2xl space-y-5">
          <h3 className="font-bold text-sm text-[var(--text-primary)] flex items-center gap-2 pb-3 border-b border-[var(--border-color)]">
            <Sliders className="w-4 h-4 text-[var(--accent-primary)]" />
            Hybrid Retrieval Preferences
          </h3>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 text-xs">
            <div>
              <label className="block text-[var(--text-primary)] font-semibold mb-1.5">
                Evidence Passages per Question ({settings.topK})
              </label>
              <input
                type="range"
                min="1"
                max="20"
                value={settings.topK}
                onChange={(e) => setSettings({ ...settings, topK: parseInt(e.target.value, 10) })}
                className="w-full accent-[var(--accent-primary)] cursor-pointer"
              />
              <span className="text-[11px] text-[var(--text-secondary)] mt-1.5 block">
                Controls how many top-ranked context chunks are passed to AI Chat.
              </span>
            </div>

            <div>
              <label className="block text-[var(--text-primary)] font-semibold mb-1.5">
                Semantic vs. Graph Balance ({settings.alpha})
              </label>
              <input
                type="range"
                min="0.0"
                max="1.0"
                step="0.05"
                value={settings.alpha}
                onChange={(e) => setSettings({ ...settings, alpha: parseFloat(e.target.value) })}
                className="w-full accent-[var(--accent-primary)] cursor-pointer"
              />
              <span className="text-[11px] text-[var(--text-secondary)] mt-1.5 block">
                1.0 prioritizes vector similarity; 0.0 prioritizes knowledge graph matches.
              </span>
            </div>
          </div>
        </div>

        {/* Answer Style Section */}
        <div className="glass-panel p-6 rounded-2xl space-y-4">
          <h3 className="font-bold text-sm text-[var(--text-primary)] flex items-center gap-2 pb-3 border-b border-[var(--border-color)]">
            <Cpu className="w-4 h-4 text-[var(--accent-primary)]" />
            Response Style Preference
          </h3>

          <div className="text-xs max-w-md">
            <label className="block text-[var(--text-primary)] font-semibold mb-1.5">
              Answer Focus ({settings.temperature})
            </label>
            <input
              type="range"
              min="0.0"
              max="1.0"
              step="0.05"
              value={settings.temperature}
              onChange={(e) => setSettings({ ...settings, temperature: parseFloat(e.target.value) })}
              className="w-full accent-[var(--accent-primary)] cursor-pointer"
            />
            <span className="text-[11px] text-[var(--text-secondary)] mt-1.5 block">
              Lower values keep answers strictly grounded in retrieved document evidence.
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};
