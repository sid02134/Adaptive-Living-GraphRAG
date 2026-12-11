import React, { useState } from 'react';
import { Send, Sliders, Sparkles, Loader2 } from 'lucide-react';
import { useApp } from '../../context/AppContext';

export const ChatInput = ({ onSendMessage, loading }) => {
  const { settings, setSettings } = useApp();
  const [query, setQuery] = useState('');
  const [showParams, setShowParams] = useState(false);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!query.trim() || loading) return;
    onSendMessage(query, settings.topK, settings.alpha);
    setQuery('');
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const samplePrompts = [
    'Give me a summary of the selected document.',
    'Compare the main approaches across my documents.',
    'Explain this concept step by step in simple words.',
  ];

  return (
    <div className="space-y-2.5">
      {/* Sample Prompts Pills */}
      <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs no-scrollbar">
        <Sparkles className="w-3.5 h-3.5 text-[var(--accent-primary)] shrink-0" />
        {samplePrompts.map((prompt, i) => (
          <button
            key={i}
            type="button"
            onClick={() => setQuery(prompt)}
            className="px-3 py-1.5 rounded-full bg-[var(--bg-secondary)] hover:bg-[var(--bg-hover)] border border-[var(--border-color)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] text-[11px] whitespace-nowrap transition-colors shrink-0"
          >
            {prompt}
          </button>
        ))}
      </div>

      {/* Parameter Controls Panel (Top-K & Alpha) */}
      {showParams && (
        <div className="glass-panel p-4 rounded-xl grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
          <div>
            <div className="flex justify-between text-[var(--text-primary)] font-medium mb-1">
              <span>Top-K Chunks ({settings.topK})</span>
              <span className="text-[var(--text-secondary)]">Retrieval Limit</span>
            </div>
            <input
              type="range"
              min="1"
              max="20"
              value={settings.topK}
              onChange={(e) => setSettings({ ...settings, topK: parseInt(e.target.value, 10) })}
              className="w-full accent-[var(--accent-primary)] cursor-pointer"
            />
          </div>

          <div>
            <div className="flex justify-between text-[var(--text-primary)] font-medium mb-1">
              <span>Hybrid Alpha ({settings.alpha})</span>
              <span className="text-[var(--text-secondary)]">Vector vs. Graph Balance</span>
            </div>
            <input
              type="range"
              min="0"
              max="1"
              step="0.05"
              value={settings.alpha}
              onChange={(e) => setSettings({ ...settings, alpha: parseFloat(e.target.value) })}
              className="w-full accent-[var(--accent-primary)] cursor-pointer"
            />
          </div>
        </div>
      )}

      {/* Query Input Box */}
      <form onSubmit={handleSubmit} className="relative flex items-center">
        <textarea
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Message Adaptive Living GraphRAG..."
          rows={2}
          disabled={loading}
          className="w-full app-input rounded-2xl py-3 pl-4 pr-24 text-sm resize-none shadow-xs"
        />

        <div className="absolute right-3 flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => setShowParams(!showParams)}
            className={`p-2 rounded-xl border transition-colors ${
              showParams
                ? 'bg-[var(--accent-soft)] border-[var(--accent-border)] text-[var(--accent-primary)]'
                : 'btn-secondary text-[var(--text-secondary)]'
            }`}
            title="Adjust Retrieval Parameters (Top-K / Alpha)"
          >
            <Sliders className="w-4 h-4" />
          </button>

          <button
            type="submit"
            disabled={!query.trim() || loading}
            className="p-2.5 rounded-xl btn-primary disabled:opacity-40 disabled:cursor-not-allowed shadow-xs"
            aria-label="Send message"
          >
            {loading ? (
              <Loader2 className="w-4 h-4 animate-spin text-white" />
            ) : (
              <Send className="w-4 h-4" />
            )}
          </button>
        </div>
      </form>
    </div>
  );
};
