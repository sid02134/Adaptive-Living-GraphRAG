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
      <div className="glass-panel p-6 rounded-3xl border border-slate-800 bg-gradient-to-r from-emerald-950/30 via-slate-900/80 to-indigo-950/40 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1.5">
          <h2 className="text-2xl sm:text-3xl font-extrabold text-slate-100 tracking-tight">
            Trust &amp; Evidence Evaluation
          </h2>
          <p className="text-xs text-slate-400 max-w-2xl leading-relaxed">
            Inspect how answers and knowledge claims are scored using semantic relevance, source reliability,
            graph consistency, and verifiable citations.
          </p>
        </div>

        <button
          onClick={() => navigate('/chat')}
          className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-indigo-600 to-cyan-600 hover:from-indigo-500 hover:to-cyan-500 text-white text-xs font-semibold flex items-center gap-2 self-start md:self-auto shadow-md shadow-indigo-500/20 transition-all"
        >
          <MessageSquare className="w-4 h-4" />
          Ask AI to Generate Score
        </button>
      </div>

      {/* Live Session Evaluation Results */}
      {activeEvaluation ? (
        <div className="space-y-6">
          {queryHistory.length > 1 && (
            <div className="glass-panel p-4 rounded-2xl border border-slate-800 space-y-2">
              <span className="text-xs font-semibold text-slate-300">
                Evaluated Questions in This Session ({queryHistory.length})
              </span>
              <div className="flex flex-wrap gap-2">
                {queryHistory.map((item, idx) => (
                  <button
                    key={item.id}
                    onClick={() => setSelectedIdx(idx)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-medium border transition-colors max-w-xs truncate ${
                      selectedIdx === idx
                        ? 'bg-cyan-500/20 border-cyan-500/40 text-cyan-200'
                        : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    {item.query} ({item.trust_percentage}%)
                  </button>
                ))}
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="glass-panel p-6 rounded-2xl border border-slate-800 flex flex-col items-center justify-between text-center space-y-5">
              <div>
                <h3 className="font-bold text-sm text-slate-200">Evaluated Answer Trust</h3>
                <p className="text-xs text-slate-400 mt-1 line-clamp-2">&ldquo;{activeEvaluation.query}&rdquo;</p>
              </div>

              <TrustGauge
                score={activeEvaluation.trust_percentage}
                size="lg"
                confidenceLevel={activeEvaluation.confidence_level}
              />

              <div className="w-full pt-4 border-t border-slate-800/80 text-xs space-y-2 text-left">
                <div className="flex justify-between">
                  <span className="text-slate-400">Citations Included:</span>
                  <span className="font-mono text-cyan-300 font-bold">
                    {activeEvaluation.citations_count} sources
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Evaluated At:</span>
                  <span className="font-mono text-slate-300">
                    {new Date(activeEvaluation.timestamp).toLocaleTimeString()}
                  </span>
                </div>
              </div>
            </div>

            <div className="lg:col-span-2 glass-panel p-6 rounded-2xl border border-slate-800 space-y-4">
              <h3 className="font-bold text-sm text-slate-200 pb-3 border-b border-slate-800 flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-cyan-400" />
                4-Tier Metric Breakdown for Selected Query
              </h3>

              <TrustBreakdownCard breakdown={activeEvaluation.trust_breakdown} />
            </div>
          </div>
        </div>
      ) : (
        <div className="glass-panel p-8 rounded-2xl border border-slate-800 text-center space-y-4">
          <div className="w-12 h-12 rounded-2xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 flex items-center justify-center mx-auto">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <div className="max-w-lg mx-auto space-y-1.5">
            <h3 className="font-bold text-base text-slate-100">No Questions Evaluated Yet in This Session</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Ask a question in AI Chat to calculate a real-time trust score and inspect its semantic similarity,
              source reliability, graph consistency, and citation coverage breakdown here.
            </p>
          </div>
          <div className="flex flex-wrap justify-center gap-3 pt-1">
            <button
              onClick={() => navigate('/chat')}
              className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-indigo-600 to-cyan-600 hover:from-indigo-500 hover:to-cyan-500 text-white text-xs font-semibold inline-flex items-center gap-2 transition-all"
            >
              <MessageSquare className="w-4 h-4" />
              Open AI Chat
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => navigate('/evolution')}
              className="px-4 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-700 text-slate-200 text-xs font-semibold inline-flex items-center gap-2 transition-colors"
            >
              <Clock className="w-4 h-4 text-cyan-400" />
              Evaluate Claim Trust
            </button>
          </div>
        </div>
      )}

      {/* Scoring Methodology Section */}
      <div className="glass-panel p-6 rounded-2xl border border-slate-800 space-y-5">
        <h3 className="font-bold text-sm text-slate-200 flex items-center gap-2">
          <Info className="w-4 h-4 text-indigo-400" />
          How Trust &amp; Confidence Scoring Works
        </h3>

        <div className="bg-slate-950 p-4 rounded-xl border border-slate-800 text-xs font-mono text-cyan-300 overflow-x-auto">
          <code>
            Answer Trust = (0.40 &times; Semantic Similarity) + (0.30 &times; Source Reliability) + (0.20 &times; Graph Consistency) + (0.10 &times; Citation Coverage)
          </code>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs text-slate-400">
          <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800">
            <h4 className="font-bold text-slate-200 mb-1 flex items-center gap-1.5">
              <Target className="w-4 h-4 text-cyan-400" /> 40% Semantic Similarity
            </h4>
            <p>Measures vector similarity between your question and the retrieved document chunks.</p>
          </div>

          <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800">
            <h4 className="font-bold text-slate-200 mb-1 flex items-center gap-1.5">
              <ShieldCheck className="w-4 h-4 text-emerald-400" /> 30% Source Reliability
            </h4>
            <p>Verifies whether retrieved passages originate from known, documented source files.</p>
          </div>

          <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800">
            <h4 className="font-bold text-slate-200 mb-1 flex items-center gap-1.5">
              <GitMerge className="w-4 h-4 text-purple-400" /> 20% Graph Consistency
            </h4>
            <p>Evaluates supporting entity-relationship connections found in the knowledge graph.</p>
          </div>

          <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800">
            <h4 className="font-bold text-slate-200 mb-1 flex items-center gap-1.5">
              <FileCheck className="w-4 h-4 text-amber-400" /> 10% Citation Coverage
            </h4>
            <p>Checks whether the generated answer includes inline citations pointing back to source evidence.</p>
          </div>
        </div>
      </div>
    </div>
  );
};
