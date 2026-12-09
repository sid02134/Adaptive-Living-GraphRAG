import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  FileText,
  MessageSquare,
  Network,
  GitMerge,
  AlertTriangle,
  Sliders,
  ShieldCheck,
  Upload,
  ArrowRight,
  BookOpen,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { DocumentCard } from '../components/DocumentCard/DocumentCard';

export const Dashboard = () => {
  const navigate = useNavigate();
  const { uploadedDocuments } = useApp();

  const featureCards = [
    {
      title: 'Upload & Process Documents',
      description:
        'Upload research PDFs to extract clean text chunks, identify key concepts, and index them for retrieval.',
      actionLabel: 'Upload Document',
      path: '/documents',
      icon: Upload,
      accent: 'bg-indigo-500/10 text-indigo-400 border-indigo-500/20',
      buttonClass: 'bg-indigo-600/20 hover:bg-indigo-600/30 text-indigo-200 border-indigo-500/30',
    },
    {
      title: 'Ask Questions with AI Chat',
      description:
        'Query your knowledge base in natural language and receive grounded answers with source citations and trust scores.',
      actionLabel: 'Ask AI',
      path: '/chat',
      icon: MessageSquare,
      accent: 'bg-cyan-500/10 text-cyan-400 border-cyan-500/20',
      buttonClass: 'bg-cyan-600/20 hover:bg-cyan-600/30 text-cyan-200 border-cyan-500/30',
    },
    {
      title: 'Explore Knowledge Graph',
      description:
        'Inspect extracted entities and semantic relationships across your documents in an interactive graph.',
      actionLabel: 'Explore Graph',
      path: '/graph',
      icon: Network,
      accent: 'bg-purple-500/10 text-purple-400 border-purple-500/20',
      buttonClass: 'bg-purple-600/20 hover:bg-purple-600/30 text-purple-200 border-purple-500/30',
    },
    {
      title: 'View Knowledge Evolution',
      description:
        'Submit new facts and see how knowledge is added, updated, replaced, or archived with temporal aging.',
      actionLabel: 'View Evolution',
      path: '/evolution',
      icon: GitMerge,
      accent: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
      buttonClass: 'bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-200 border-emerald-500/30',
    },
    {
      title: 'Resolve Conflicting Knowledge',
      description:
        'Review contradicting claims detected across sources and apply transparent policy or manual resolutions.',
      actionLabel: 'Resolve Conflicts',
      path: '/evolution?tab=conflicts',
      icon: AlertTriangle,
      accent: 'bg-amber-500/10 text-amber-400 border-amber-500/20',
      buttonClass: 'bg-amber-600/20 hover:bg-amber-600/30 text-amber-200 border-amber-500/30',
    },
    {
      title: 'Adaptive Retrieval',
      description:
        'Adjust semantic, graph, trust, and freshness weights to rank relevant evidence—including historical facts.',
      actionLabel: 'Try Adaptive Retrieval',
      path: '/evolution?tab=retrieval',
      icon: Sliders,
      accent: 'bg-sky-500/10 text-sky-400 border-sky-500/20',
      buttonClass: 'bg-sky-600/20 hover:bg-sky-600/30 text-sky-200 border-sky-500/30',
    },
  ];

  const workflowSteps = [
    {
      step: '01',
      title: 'Ingest Documents',
      detail: 'Upload PDFs to split text into searchable chunks and extract named entities and relationships.',
    },
    {
      step: '02',
      title: 'Evolve & Verify',
      detail: 'Evaluate incoming claims for source trust, temporal freshness, and contradictions without losing history.',
    },
    {
      step: '03',
      title: 'Retrieve Cited Answers',
      detail: 'Combine vector similarity and graph context to generate answers with verifiable evidence and trust scores.',
    },
  ];

  return (
    <div className="space-y-8">
      {/* Hero Banner */}
      <div className="glass-panel p-6 sm:p-8 rounded-3xl border border-slate-800 bg-gradient-to-r from-indigo-950/50 via-slate-900/75 to-cyan-950/35 flex flex-col lg:flex-row lg:items-center justify-between gap-6">
        <div className="space-y-2.5 max-w-2xl">
          <div className="inline-flex items-center gap-2 text-xs font-semibold text-cyan-400">
            <BookOpen className="w-4 h-4" />
            <span>Trust-Aware Knowledge Research Workspace</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-100 tracking-tight">
            Adaptive Living GraphRAG
          </h1>
          <p className="text-sm text-slate-300 leading-relaxed">
            Upload research documents, ask grounded AI questions with verifiable citations, explore connected
            concepts, and evolve knowledge dynamically over time with conflict resolution and trust scoring.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 shrink-0">
          <button
            onClick={() => navigate('/documents')}
            className="px-4 py-3 rounded-2xl bg-slate-900 hover:bg-slate-800 border border-slate-700 text-slate-100 font-semibold text-xs flex items-center gap-2 transition-colors"
          >
            <Upload className="w-4 h-4 text-cyan-400" />
            Upload Document
          </button>

          <button
            onClick={() => navigate('/chat')}
            className="px-5 py-3 rounded-2xl bg-gradient-to-r from-indigo-600 to-cyan-600 hover:from-indigo-500 hover:to-cyan-500 text-white font-bold text-xs shadow-lg shadow-indigo-500/25 flex items-center gap-2 transition-all"
          >
            <MessageSquare className="w-4 h-4" />
            Ask AI
          </button>
        </div>
      </div>

      {/* Core Feature Cards */}
      <section className="space-y-4">
        <div>
          <h2 className="text-lg font-bold text-slate-100">Core Capabilities</h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Select any workflow below to upload documents, query knowledge, or inspect dynamic evolution.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {featureCards.map((card) => {
            const Icon = card.icon;
            return (
              <div
                key={card.title}
                className="glass-panel-interactive rounded-2xl p-5 flex flex-col justify-between gap-5"
              >
                <div className="space-y-3">
                  <div className={`w-10 h-10 rounded-xl border flex items-center justify-center ${card.accent}`}>
                    <Icon className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="font-bold text-sm text-slate-100">{card.title}</h3>
                    <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">{card.description}</p>
                  </div>
                </div>

                <button
                  onClick={() => navigate(card.path)}
                  className={`w-full py-2.5 px-3.5 rounded-xl border text-xs font-semibold flex items-center justify-between transition-colors ${card.buttonClass}`}
                >
                  <span>{card.actionLabel}</span>
                  <ArrowRight className="w-4 h-4" />
                </button>
              </div>
            );
          })}
        </div>
      </section>

      {/* How It Works + Trust Highlight */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 glass-panel p-6 rounded-2xl border border-slate-800 space-y-4">
          <h2 className="font-bold text-sm text-slate-100">How Adaptive Living GraphRAG Works</h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            {workflowSteps.map((item) => (
              <div
                key={item.step}
                className="p-4 rounded-xl bg-slate-900/60 border border-slate-800/80 space-y-1.5"
              >
                <span className="text-xs font-mono font-bold text-cyan-400">{item.step}</span>
                <h3 className="font-bold text-xs text-slate-200">{item.title}</h3>
                <p className="text-xs text-slate-400 leading-relaxed">{item.detail}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-panel p-6 rounded-2xl border border-slate-800 flex flex-col justify-between gap-4">
          <div className="space-y-2">
            <div className="w-10 h-10 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 flex items-center justify-center">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <h2 className="font-bold text-sm text-slate-100">Trust &amp; Evidence Evaluation</h2>
            <p className="text-xs text-slate-400 leading-relaxed">
              Every AI answer is scored across semantic relevance, source reliability, graph consistency, and
              citation coverage—and every new claim is checked for confidence and freshness.
            </p>
          </div>

          <button
            onClick={() => navigate('/trust')}
            className="w-full py-2.5 px-3.5 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-700 text-xs font-semibold text-slate-200 flex items-center justify-between transition-colors"
          >
            <span>Explore Trust Evaluation</span>
            <ArrowRight className="w-4 h-4 text-emerald-400" />
          </button>
        </div>
      </div>

      {/* Session Uploaded Documents (shown only when documents are uploaded in this session) */}
      {uploadedDocuments.length > 0 && (
        <div className="glass-panel p-6 rounded-2xl border border-slate-800 space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <h2 className="font-bold text-sm text-slate-200 flex items-center gap-2">
              <FileText className="w-4 h-4 text-indigo-400" />
              Documents Uploaded in This Session ({uploadedDocuments.length})
            </h2>
            <button
              onClick={() => navigate('/documents')}
              className="text-xs text-cyan-400 hover:text-cyan-300 font-semibold flex items-center gap-1"
            >
              Manage Documents <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {uploadedDocuments.map((doc) => (
              <DocumentCard key={doc.id} doc={doc} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
