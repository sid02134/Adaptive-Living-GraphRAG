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
        'Upload research PDFs to extract page-tracked text chunks, identify key concepts, and index them for retrieval.',
      actionLabel: 'Upload Document',
      path: '/documents',
      icon: Upload,
      accent: 'bg-blue-50 text-blue-600 border-blue-200',
    },
    {
      title: 'Ask Questions with AI Chat',
      description:
        'Query one or multiple documents in natural language with conversational memory and page-level citations.',
      actionLabel: 'Ask AI',
      path: '/chat',
      icon: MessageSquare,
      accent: 'bg-indigo-50 text-indigo-600 border-indigo-200',
    },
    {
      title: 'Explore Knowledge Graph',
      description:
        'Inspect extracted entities and typed semantic relationships stored in Neo4j in an interactive graph.',
      actionLabel: 'Explore Graph',
      path: '/graph',
      icon: Network,
      accent: 'bg-purple-50 text-purple-600 border-purple-200',
    },
    {
      title: 'View Knowledge Evolution',
      description:
        'Submit new facts and see how knowledge is added, updated, replaced, or archived with temporal aging.',
      actionLabel: 'View Evolution',
      path: '/evolution',
      icon: GitMerge,
      accent: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    },
    {
      title: 'Resolve Conflicting Knowledge',
      description:
        'Review contradicting claims detected across sources and apply transparent policy or manual resolutions.',
      actionLabel: 'Resolve Conflicts',
      path: '/evolution?tab=conflicts',
      icon: AlertTriangle,
      accent: 'bg-amber-50 text-amber-700 border-amber-200',
    },
    {
      title: 'Adaptive Retrieval',
      description:
        'Adjust semantic, graph, trust, and freshness weights to rank relevant evidence—including historical facts.',
      actionLabel: 'Try Adaptive Retrieval',
      path: '/evolution?tab=retrieval',
      icon: Sliders,
      accent: 'bg-sky-50 text-sky-600 border-sky-200',
    },
  ];

  const workflowSteps = [
    {
      step: '01',
      title: 'Ingest Documents',
      detail: 'Upload PDFs to split text into page-aware chunks and extract named entities and typed relationships.',
    },
    {
      step: '02',
      title: 'Evolve & Verify',
      detail: 'Evaluate incoming claims for source trust, temporal freshness, and contradictions without losing history.',
    },
    {
      step: '03',
      title: 'Retrieve Cited Answers',
      detail: 'Fuse vector similarity, BM25 lexical matching, and Neo4j graph context to answer with verifiable evidence.',
    },
  ];

  return (
    <div className="space-y-8">
      {/* Hero Banner */}
      <div className="glass-panel p-6 sm:p-8 rounded-3xl flex flex-col lg:flex-row lg:items-center justify-between gap-6">
        <div className="space-y-2.5 max-w-2xl">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[var(--accent-soft)] border border-[var(--accent-border)] text-xs font-semibold text-[var(--accent-primary)]">
            <BookOpen className="w-3.5 h-3.5" />
            <span>Trust-Aware Knowledge Research Workspace</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-[var(--text-primary)] tracking-tight">
            Adaptive Living GraphRAG
          </h1>
          <p className="text-sm text-[var(--text-secondary)] leading-relaxed">
            Upload research documents, ask grounded AI questions across multiple PDFs with page citations, explore connected
            Neo4j graphs, and evolve knowledge dynamically over time.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 shrink-0">
          <button
            onClick={() => navigate('/documents')}
            className="px-4 py-2.5 rounded-xl btn-secondary font-semibold text-xs flex items-center gap-2"
          >
            <Upload className="w-4 h-4 text-[var(--accent-primary)]" />
            Upload Document
          </button>

          <button
            onClick={() => navigate('/chat')}
            className="px-5 py-2.5 rounded-xl btn-primary font-semibold text-xs shadow-xs flex items-center gap-2"
          >
            <MessageSquare className="w-4 h-4" />
            Ask AI
          </button>
        </div>
      </div>

      {/* Core Feature Cards */}
      <section className="space-y-4">
        <div>
          <h2 className="text-lg font-bold text-[var(--text-primary)]">Core Capabilities</h2>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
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
                    <h3 className="font-bold text-sm text-[var(--text-primary)]">{card.title}</h3>
                    <p className="text-xs text-[var(--text-secondary)] mt-1.5 leading-relaxed">{card.description}</p>
                  </div>
                </div>

                <button
                  onClick={() => navigate(card.path)}
                  className="w-full py-2.5 px-3.5 rounded-xl btn-secondary text-xs font-semibold flex items-center justify-between"
                >
                  <span>{card.actionLabel}</span>
                  <ArrowRight className="w-4 h-4 text-[var(--accent-primary)]" />
                </button>
              </div>
            );
          })}
        </div>
      </section>

      {/* How It Works + Trust Highlight */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 glass-panel p-6 rounded-2xl space-y-4">
          <h2 className="font-bold text-sm text-[var(--text-primary)]">How Adaptive Living GraphRAG Works</h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            {workflowSteps.map((item) => (
              <div key={item.step} className="p-4 rounded-xl surface-secondary space-y-1.5">
                <span className="text-xs font-mono font-bold text-[var(--accent-primary)]">{item.step}</span>
                <h3 className="font-bold text-xs text-[var(--text-primary)]">{item.title}</h3>
                <p className="text-xs text-[var(--text-secondary)] leading-relaxed">{item.detail}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-panel p-6 rounded-2xl flex flex-col justify-between gap-4">
          <div className="space-y-2">
            <div className="w-10 h-10 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-700 flex items-center justify-center">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <h2 className="font-bold text-sm text-[var(--text-primary)]">Trust &amp; Evidence Evaluation</h2>
            <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
              Every AI answer is verified against semantic relevance, source reliability, graph consistency, and
              citation coverage—and every new claim is evaluated for freshness and contradictions.
            </p>
          </div>

          <button
            onClick={() => navigate('/trust')}
            className="w-full py-2.5 px-3.5 rounded-xl btn-secondary text-xs font-semibold flex items-center justify-between"
          >
            <span>Explore Trust Evaluation</span>
            <ArrowRight className="w-4 h-4 text-emerald-600" />
          </button>
        </div>
      </div>

      {/* Indexed Documents */}
      {uploadedDocuments.length > 0 && (
        <div className="glass-panel p-6 rounded-2xl space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-[var(--border-color)]">
            <h2 className="font-bold text-sm text-[var(--text-primary)] flex items-center gap-2">
              <FileText className="w-4 h-4 text-[var(--accent-primary)]" />
              Indexed Documents ({uploadedDocuments.length})
            </h2>
            <button
              onClick={() => navigate('/documents')}
              className="text-xs text-[var(--accent-primary)] hover:underline font-semibold flex items-center gap-1"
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
