import React from 'react';
import { Target, ShieldCheck, GitMerge, FileCheck } from 'lucide-react';

export const TrustBreakdownCard = ({ breakdown }) => {
  const metrics = [
    {
      name: 'Semantic Similarity',
      weight: '40%',
      value: breakdown?.semantic_similarity ?? 0,
      icon: Target,
      color: 'bg-blue-600',
      description: 'Vector embedding relevance match against the question',
    },
    {
      name: 'Source Reliability',
      weight: '30%',
      value: breakdown?.source_reliability ?? 0,
      icon: ShieldCheck,
      color: 'bg-emerald-600',
      description: 'Source file provenance & ingestion reliability',
    },
    {
      name: 'Graph Consistency',
      weight: '20%',
      value: breakdown?.graph_consistency ?? 0,
      icon: GitMerge,
      color: 'bg-indigo-600',
      description: 'Knowledge graph entity relationship verification depth',
    },
    {
      name: 'Citation Coverage',
      weight: '10%',
      value: breakdown?.citation_coverage ?? 0,
      icon: FileCheck,
      color: 'bg-amber-500',
      description: 'Verifiable inline source attribution ratio',
    },
  ];

  return (
    <div className="space-y-4">
      {metrics.map((item) => {
        const Icon = item.icon;
        const score = typeof item.value === 'number' ? item.value : parseFloat(item.value) || 0;

        return (
          <div key={item.name} className="glass-panel p-4 rounded-xl">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-lg surface-secondary text-[var(--accent-primary)]">
                  <Icon className="w-4 h-4" />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-xs text-[var(--text-primary)]">{item.name}</span>
                    <span className="text-[10px] font-semibold text-[var(--text-secondary)] surface-secondary px-1.5 py-0.5 rounded">
                      {item.weight}
                    </span>
                  </div>
                  <p className="text-[11px] text-[var(--text-secondary)] mt-0.5">{item.description}</p>
                </div>
              </div>
              <span className="font-mono font-bold text-sm text-[var(--accent-primary)]">{score.toFixed(1)}%</span>
            </div>

            {/* Progress Bar */}
            <div className="w-full bg-[var(--bg-sidebar)] rounded-full h-2 overflow-hidden border border-[var(--border-color)]">
              <div
                className={`h-full rounded-full ${item.color} transition-all duration-700 ease-out`}
                style={{ width: `${Math.min(100, Math.max(0, score))}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
};
