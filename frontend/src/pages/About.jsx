import React from 'react';
import { Brain, Layers, GitFork, GitMerge, ShieldCheck, Sliders, Code2, BookOpen } from 'lucide-react';

export const About = () => {
  const modules = [
    {
      id: 'Stage 1',
      title: 'Document Ingestion',
      icon: Layers,
      color: 'border-indigo-500/40 text-indigo-400 bg-indigo-950/20',
      details: 'Parses PDF documents, cleans extracted text, and splits content into overlapping chunks.',
    },
    {
      id: 'Stage 2',
      title: 'Knowledge Representation',
      icon: GitFork,
      color: 'border-cyan-500/40 text-cyan-400 bg-cyan-950/20',
      details: 'Generates dense vector embeddings, extracts named entities, and builds semantic graph links.',
    },
    {
      id: 'Stage 3',
      title: 'Hybrid GraphRAG Retrieval',
      icon: Brain,
      color: 'border-purple-500/40 text-purple-400 bg-purple-950/20',
      details: 'Combines vector similarity search with graph neighborhood traversal to gather context.',
    },
    {
      id: 'Stage 4',
      title: 'LLM & Trust Evaluation',
      icon: ShieldCheck,
      color: 'border-emerald-500/40 text-emerald-400 bg-emerald-950/20',
      details: 'Generates grounded answers with inline citations and computes multi-factor trust scores.',
    },
    {
      id: 'Stage 5',
      title: 'Dynamic Knowledge Evolution',
      icon: GitMerge,
      color: 'border-pink-500/40 text-pink-400 bg-pink-950/20',
      details: 'Evaluates new facts (ADD, UPDATE, REPLACE, ARCHIVE, REJECT), resolves conflicts, and models temporal aging.',
    },
    {
      id: 'Stage 6',
      title: '4-Factor Adaptive Retrieval',
      icon: Sliders,
      color: 'border-amber-500/40 text-amber-400 bg-amber-950/20',
      details: 'Ranks evidence by blending vector relevance, graph score, trust confidence, and freshness.',
    },
  ];

  const capabilities = [
    { name: 'PDF Document Indexing', role: 'Automated parsing, cleaning, and chunking' },
    { name: 'Hybrid Vector & Graph Search', role: 'Combines semantic matching with entity links' },
    { name: 'Cited AI Question Answering', role: 'Grounded responses with expandable source evidence' },
    { name: '4-Tier Answer Trust Scoring', role: 'Relevance, reliability, graph consistency, and citations' },
    { name: 'Conflict Resolution Policies', role: 'Weighted Hybrid, Latest Wins, Highest Trust, Preserve Both' },
    { name: 'Temporal Knowledge Aging', role: 'Exponential freshness decay and historical retrieval' },
  ];

  return (
    <div className="space-y-8 max-w-4xl mx-auto">
      {/* Header */}
      <div className="glass-panel p-8 rounded-3xl border border-slate-800 bg-gradient-to-r from-indigo-950/50 via-slate-900/80 to-purple-950/40 text-center space-y-3">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-bold bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
          <BookOpen className="w-3.5 h-3.5" />
          EDI Capstone Research Project
        </div>
        <h1 className="text-3xl sm:text-4xl font-extrabold text-slate-100 tracking-tight">
          Adaptive Living GraphRAG
        </h1>
        <p className="text-sm text-slate-300 max-w-2xl mx-auto">
          A Trust-Aware Dynamic Knowledge Evolution Framework for Real-Time LLM Retrieval
        </p>
      </div>

      {/* Pipeline Architecture */}
      <div className="glass-panel p-6 rounded-3xl border border-slate-800 space-y-6">
        <h3 className="font-bold text-base text-slate-200 text-center">
          End-to-End Framework Workflow
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {modules.map((mod) => {
            const Icon = mod.icon;
            return (
              <div
                key={mod.id}
                className={`glass-panel p-4 rounded-2xl border ${mod.color} flex flex-col justify-between space-y-3`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-[10px] uppercase font-bold tracking-wider opacity-80">{mod.id}</span>
                  <div className="p-2 rounded-xl bg-slate-950 border border-slate-800">
                    <Icon className="w-4 h-4" />
                  </div>
                </div>

                <div>
                  <h4 className="font-bold text-sm text-slate-100">{mod.title}</h4>
                  <p className="text-xs text-slate-400 mt-1 leading-relaxed">{mod.details}</p>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Key Capabilities */}
      <div className="glass-panel p-6 rounded-3xl border border-slate-800 space-y-4">
        <h3 className="font-bold text-base text-slate-200 flex items-center gap-2">
          <Code2 className="w-5 h-5 text-cyan-400" />
          Implemented Framework Capabilities
        </h3>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          {capabilities.map((item) => (
            <div
              key={item.name}
              className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 flex flex-col gap-1"
            >
              <span className="font-bold text-slate-200">{item.name}</span>
              <span className="text-[11px] text-slate-400">{item.role}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
