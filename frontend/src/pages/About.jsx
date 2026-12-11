import React from 'react';
import { Brain, Layers, GitFork, GitMerge, ShieldCheck, Sliders, Code2, BookOpen } from 'lucide-react';

export const About = () => {
  const modules = [
    {
      id: 'Module 1',
      title: 'Document Ingestion',
      icon: Layers,
      accent: 'bg-blue-50 text-blue-600 border-blue-200',
      details: 'Parses PDF documents with page-number tracking, cleans extracted text, and splits content into chunks.',
    },
    {
      id: 'Module 2',
      title: 'Knowledge Representation',
      icon: GitFork,
      accent: 'bg-sky-50 text-sky-600 border-sky-200',
      details: 'Generates dense vector embeddings in ChromaDB, extracts entities with spaCy, and stores semantic triples in Neo4j.',
    },
    {
      id: 'Module 3',
      title: 'GraphRAG Retrieval',
      icon: Brain,
      accent: 'bg-indigo-50 text-indigo-600 border-indigo-200',
      details: 'Combines ChromaDB vector search, corpus BM25 keyword matching, Neo4j subgraphs, and lightweight reranking.',
    },
    {
      id: 'Module 4',
      title: 'LLM & Trust Engine',
      icon: ShieldCheck,
      accent: 'bg-emerald-50 text-emerald-700 border-emerald-200',
      details: 'Generates grounded Llama 3 answers with verified page citations and 4-tier trust scoring (40/30/20/10).',
    },
    {
      id: 'Module 5',
      title: 'Backend API & Memory',
      icon: Sliders,
      accent: 'bg-purple-50 text-purple-600 border-purple-200',
      details: 'Provides FastAPI endpoints for upload, multi-document chat sessions, dynamic graph exploration, and evolution.',
    },
    {
      id: 'Module 6',
      title: 'Dynamic Knowledge Evolution',
      icon: GitMerge,
      accent: 'bg-amber-50 text-amber-700 border-amber-200',
      details: 'Evaluates new facts (ADD, UPDATE, REPLACE, ARCHIVE, REJECT), resolves conflicts, and applies temporal aging.',
    },
  ];

  const capabilities = [
    { name: 'Page-Aware PDF Indexing', role: 'Automated parsing, cleaning, chunking, and page metadata retention' },
    { name: 'Hybrid Vector, BM25 & Graph Search', role: 'Combines semantic matching, exact keywords, and entity triples' },
    { name: 'Session-Isolated AI Chat', role: 'Multi-document Q&A with conversational follow-ups and citations' },
    { name: '4-Tier Answer Trust Scoring', role: 'Relevance (40%), reliability (30%), graph consistency (20%), citations (10%)' },
    { name: 'Conflict Resolution Policies', role: 'Weighted Hybrid, Latest Wins, Highest Trust, Preserve Both' },
    { name: 'Interactive Neo4j Knowledge Graph', role: 'Evidence-backed typed relationships with node/edge inspection' },
  ];

  return (
    <div className="space-y-8 max-w-4xl mx-auto">
      {/* Header */}
      <div className="glass-panel p-8 rounded-3xl text-center space-y-3">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-bold bg-[var(--accent-soft)] text-[var(--accent-primary)] border border-[var(--accent-border)]">
          <BookOpen className="w-3.5 h-3.5" />
          EDI Capstone Research Project
        </div>
        <h1 className="text-3xl sm:text-4xl font-extrabold text-[var(--text-primary)] tracking-tight">
          Adaptive Living GraphRAG
        </h1>
        <p className="text-sm text-[var(--text-secondary)] max-w-2xl mx-auto">
          A Trust-Aware Dynamic Knowledge Evolution Framework for Real-Time LLM Retrieval
        </p>
      </div>

      {/* Pipeline Architecture */}
      <div className="glass-panel p-6 rounded-3xl space-y-6">
        <h3 className="font-bold text-base text-[var(--text-primary)] text-center">
          Six-Module System Architecture
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {modules.map((mod) => {
            const Icon = mod.icon;
            return (
              <div key={mod.id} className="glass-panel-interactive p-4 rounded-2xl flex flex-col justify-between space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] uppercase font-bold tracking-wider text-[var(--text-secondary)]">
                    {mod.id}
                  </span>
                  <div className={`p-2 rounded-xl border ${mod.accent}`}>
                    <Icon className="w-4 h-4" />
                  </div>
                </div>

                <div>
                  <h4 className="font-bold text-sm text-[var(--text-primary)]">{mod.title}</h4>
                  <p className="text-xs text-[var(--text-secondary)] mt-1 leading-relaxed">{mod.details}</p>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Key Capabilities */}
      <div className="glass-panel p-6 rounded-3xl space-y-4">
        <h3 className="font-bold text-base text-[var(--text-primary)] flex items-center gap-2">
          <Code2 className="w-5 h-5 text-[var(--accent-primary)]" />
          Implemented Framework Capabilities
        </h3>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          {capabilities.map((item) => (
            <div key={item.name} className="p-3.5 rounded-xl surface-secondary flex flex-col gap-1">
              <span className="font-bold text-[var(--text-primary)]">{item.name}</span>
              <span className="text-[11px] text-[var(--text-secondary)]">{item.role}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
