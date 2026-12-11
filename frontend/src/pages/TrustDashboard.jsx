import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ShieldCheck,
  Target,
  GitMerge,
  FileCheck,
  Info,
  MessageSquare,
  Clock,
  ArrowRight,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { TrustGauge } from '../components/TrustScore/TrustGauge';
import { TrustBreakdownCard } from '../components/TrustScore/TrustBreakdownCard';

export const TrustDashboard = () => {
  const navigate = useNavigate();
  const { queryHistory } = useApp();
  const [selectedIdx, setSelectedIdx] = useState(0);

  const activeEvaluation = queryHistory[selectedIdx] || null;

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="glass-panel p-6 rounded-3xl flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1.5">
          <h2 className="text-2xl sm:text-3xl font-extrabold text-[var(--text-primary)] tracking-tight">
            Trust &amp; Evidence Evaluation
          </h2>
          <p className="text-xs text-[var(--text-secondary)] max-w-2xl leading-relaxed">
            Inspect how answers and knowledge claims are scored using semantic similarity (40%), source reliability (30%),
            graph consistency (20%), and citation coverage (10%).
          </p>
        </div>

        <button
          onClick={() => navigate('/chat')}
          className="px-4 py-2.5 rounded-xl btn-primary text-xs font-semibold flex items-center gap-2 self-start md:self-auto shadow-xs"
        >
          <MessageSquare className="w-4 h-4" />
          Ask AI to Generate Score
        </button>
      </div>

      {/* Live Session Evaluation Results */}
      {activeEvaluation ? (
        <div className="space-y-6">
          {queryHistory.length > 1 && (
            <div className="glass-panel p-4 rounded-2xl space-y-2">
              <span className="text-xs font-semibold text-[var(--text-primary)]">
                Evaluated Questions in This Session ({queryHistory.length})
              </span>
              <div className="flex flex-wrap gap-2">
                {queryHistory.map((item, idx) => (
                  <button
                    key={item.id}
                    onClick={() => setSelectedIdx(idx)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-medium border transition-colors max-w-xs truncate ${
                      selectedIdx === idx
                        ? 'bg-[var(--accent-soft)] border-[var(--accent-border)] text-[var(--accent-primary)] font-semibold'
                        : 'btn-secondary text-[var(--text-secondary)]'
                    }`}
                  >
                    {item.query} ({item.trust_percentage}%)
                  </button>
                ))}
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="glass-panel p-6 rounded-2xl flex flex-col items-center justify-between text-center space-y-5">
              <div>
                <h3 className="font-bold text-sm text-[var(--text-primary)]">Evaluated Answer Trust</h3>
                <p className="text-xs text-[var(--text-secondary)] mt-1 line-clamp-2">
                  &ldquo;{activeEvaluation.query}&rdquo;
                </p>
              </div>

              <TrustGauge
                score={activeEvaluation.trust_percentage}
                size="lg"
                confidenceLevel={activeEvaluation.confidence_level}
              />

              <div className="w-full pt-4 border-t border-[var(--border-color)] text-xs space-y-2 text-left">
                <div className="flex justify-between">
                  <span className="text-[var(--text-secondary)]">Citations Included:</span>
                  <span className="font-mono text-[var(--accent-primary)] font-bold">
                    {activeEvaluation.citations_count} sources
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[var(--text-secondary)]">Evaluated At:</span>
                  <span className="font-mono text-[var(--text-primary)]">
                    {new Date(activeEvaluation.timestamp).toLocaleTimeString()}
                  </span>
                </div>
              </div>
            </div>

            <div className="lg:col-span-2 glass-panel p-6 rounded-2xl space-y-4">
              <h3 className="font-bold text-sm text-[var(--text-primary)] pb-3 border-b border-[var(--border-color)] flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-[var(--accent-primary)]" />
                4-Tier Metric Breakdown for Selected Query
              </h3>

              <TrustBreakdownCard breakdown={activeEvaluation.trust_breakdown} />
            </div>
          </div>
        </div>
      ) : (
        <div className="glass-panel p-8 rounded-2xl text-center space-y-4">
          <div className="w-12 h-12 rounded-2xl bg-emerald-50 border border-emerald-200 text-emerald-700 flex items-center justify-center mx-auto">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <div className="max-w-lg mx-auto space-y-1.5">
            <h3 className="font-bold text-base text-[var(--text-primary)]">
              No Questions Evaluated Yet in This Session
            </h3>
            <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
              Ask a question in AI Chat to calculate a real-time trust score and inspect its semantic similarity,
              source reliability, graph consistency, and citation coverage breakdown here.
            </p>
          </div>
          <div className="flex flex-wrap justify-center gap-3 pt-1">
            <button
              onClick={() => navigate('/chat')}
              className="px-4 py-2.5 rounded-xl btn-primary text-xs font-semibold inline-flex items-center gap-2"
            >
              <MessageSquare className="w-4 h-4" />
              Open AI Chat
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => navigate('/evolution')}
              className="px-4 py-2.5 rounded-xl btn-secondary text-xs font-semibold inline-flex items-center gap-2"
            >
              <Clock className="w-4 h-4 text-[var(--accent-primary)]" />
              Evaluate Claim Trust
            </button>
          </div>
        </div>
      )}

      {/* Scoring Methodology Section */}
      <div className="glass-panel p-6 rounded-2xl space-y-5">
        <h3 className="font-bold text-sm text-[var(--text-primary)] flex items-center gap-2">
          <Info className="w-4 h-4 text-[var(--accent-primary)]" />
          How Trust &amp; Confidence Scoring Works
        </h3>

        <div className="surface-secondary p-4 rounded-xl text-xs font-mono text-[var(--accent-primary)] overflow-x-auto">
          <code>
            Answer Trust = (0.40 &times; Semantic Similarity) + (0.30 &times; Source Reliability) + (0.20 &times; Graph Consistency) + (0.10 &times; Citation Coverage)
          </code>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs text-[var(--text-secondary)]">
          <div className="p-4 rounded-xl surface-secondary">
            <h4 className="font-bold text-[var(--text-primary)] mb-1 flex items-center gap-1.5">
              <Target className="w-4 h-4 text-[var(--accent-primary)]" /> 40% Semantic Similarity
            </h4>
            <p>Measures vector similarity between your question and the retrieved document chunks.</p>
          </div>

          <div className="p-4 rounded-xl surface-secondary">
            <h4 className="font-bold text-[var(--text-primary)] mb-1 flex items-center gap-1.5">
              <ShieldCheck className="w-4 h-4 text-emerald-600" /> 30% Source Reliability
            </h4>
            <p>Verifies whether retrieved passages originate from known, documented source files.</p>
          </div>

          <div className="p-4 rounded-xl surface-secondary">
            <h4 className="font-bold text-[var(--text-primary)] mb-1 flex items-center gap-1.5">
              <GitMerge className="w-4 h-4 text-indigo-600" /> 20% Graph Consistency
            </h4>
            <p>Evaluates supporting entity-relationship connections found in the knowledge graph.</p>
          </div>

          <div className="p-4 rounded-xl surface-secondary">
            <h4 className="font-bold text-[var(--text-primary)] mb-1 flex items-center gap-1.5">
              <FileCheck className="w-4 h-4 text-amber-600" /> 10% Citation Coverage
            </h4>
            <p>Checks whether the generated answer includes inline citations pointing back to source evidence.</p>
          </div>
        </div>
      </div>
    </div>
  );
};
