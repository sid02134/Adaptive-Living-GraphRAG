import React from 'react';
import { Settings as SettingsIcon, Sliders, Cpu } from 'lucide-react';
import { useApp } from '../context/AppContext';

export const Settings = () => {
  const { settings, setSettings } = useApp();

  return (
    <div className="space-y-8 max-w-4xl mx-auto">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-extrabold text-slate-100 tracking-tight flex items-center gap-2">
          <SettingsIcon className="w-6 h-6 text-cyan-400" />
          Search &amp; Answer Preferences
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Adjust how many evidence passages are retrieved and how semantic and graph signals are balanced in AI Chat.
        </p>
      </div>

      <div className="space-y-6">
        {/* Retrieval Parameters */}
        <div className="glass-panel p-6 rounded-2xl border border-slate-800 space-y-5">
          <h3 className="font-bold text-sm text-slate-200 flex items-center gap-2 pb-3 border-b border-slate-800">
            <Sliders className="w-4 h-4 text-cyan-400" />
            Hybrid Retrieval Preferences
          </h3>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 text-xs">
            <div>
              <label className="block text-slate-300 font-semibold mb-1.5">
                Evidence Passages per Question ({settings.topK})
              </label>
              <input
                type="range"
                min="1"
                max="20"
                value={settings.topK}
                onChange={(e) => setSettings({ ...settings, topK: parseInt(e.target.value, 10) })}
                className="w-full accent-cyan-400 bg-slate-800 rounded-lg cursor-pointer"
              />
              <span className="text-[11px] text-slate-400 mt-1.5 block">
                Controls how many top-ranked context chunks are passed to AI Chat.
              </span>
            </div>

            <div>
              <label className="block text-slate-300 font-semibold mb-1.5">
                Semantic vs. Graph Balance ({settings.alpha})
              </label>
              <input
                type="range"
                min="0.0"
                max="1.0"
                step="0.05"
                value={settings.alpha}
                onChange={(e) => setSettings({ ...settings, alpha: parseFloat(e.target.value) })}
                className="w-full accent-indigo-400 bg-slate-800 rounded-lg cursor-pointer"
              />
              <span className="text-[11px] text-slate-400 mt-1.5 block">
                1.0 prioritizes vector similarity; 0.0 prioritizes knowledge graph matches.
              </span>
            </div>
          </div>
        </div>

        {/* Answer Style Section */}
        <div className="glass-panel p-6 rounded-2xl border border-slate-800 space-y-4">
          <h3 className="font-bold text-sm text-slate-200 flex items-center gap-2 pb-3 border-b border-slate-800">
            <Cpu className="w-4 h-4 text-purple-400" />
            Response Style Preference
          </h3>

          <div className="text-xs max-w-md">
            <label className="block text-slate-300 font-semibold mb-1.5">
              Answer Focus ({settings.temperature})
            </label>
            <input
              type="range"
              min="0.0"
              max="1.0"
              step="0.05"
              value={settings.temperature}
              onChange={(e) => setSettings({ ...settings, temperature: parseFloat(e.target.value) })}
              className="w-full accent-purple-400 bg-slate-800 rounded-lg cursor-pointer"
            />
            <span className="text-[11px] text-slate-400 mt-1.5 block">
              Lower values keep answers strictly grounded in retrieved document evidence.
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};
