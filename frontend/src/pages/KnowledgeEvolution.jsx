import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  GitMerge,
  ShieldCheck,
  Clock,
  Sparkles,
  AlertTriangle,
  RefreshCw,
  PlusCircle,
  Search,
  XCircle,
  Archive,
  Sliders,
  Layers,
  Activity,
} from 'lucide-react';
import { evolutionService } from '../services/evolutionService';
import { ErrorCard } from '../components/ErrorState/ErrorCard';

const VALID_TABS = ['overview', 'evolve', 'conflicts', 'retrieval', 'history'];

export const KnowledgeEvolution = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = VALID_TABS.includes(searchParams.get('tab')) ? searchParams.get('tab') : 'overview';
  const [activeTab, setActiveTab] = useState(initialTab);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [statusData, setStatusData] = useState(null);
  const [historyData, setHistoryData] = useState([]);
  const [conflictsData, setConflictsData] = useState([]);

  const [updateForm, setUpdateForm] = useState({
    subject: '',
    predicate: '',
    object: '',
    source: 'user_input',
    source_type: 'official_doc',
    confidence: 0.85,
    context_chunk: '',
  });
  const [updateResult, setUpdateResult] = useState(null);

  const [retrievalQuery, setRetrievalQuery] = useState('');
  const [weights, setWeights] = useState({
    vector_weight: 0.35,
    graph_weight: 0.25,
    trust_weight: 0.20,
    freshness_weight: 0.20,
  });
  const [includeHistorical, setIncludeHistorical] = useState(false);
  const [retrievalResults, setRetrievalResults] = useState(null);

  useEffect(() => {
    const tabParam = searchParams.get('tab');
    if (tabParam && VALID_TABS.includes(tabParam)) {
      setActiveTab(tabParam);
    }
  }, [searchParams]);

  const handleTabChange = (tabId) => {
    setActiveTab(tabId);
    setError(null);
    if (tabId === 'overview') {
      setSearchParams({});
    } else {
      setSearchParams({ tab: tabId });
    }
  };

  const fetchDashboardData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [statusRes, historyRes, conflictsRes] = await Promise.all([
        evolutionService.getStatus().catch(() => null),
        evolutionService.getHistory(30).catch(() => ({ history: [] })),
        evolutionService.getConflicts().catch(() => ({ conflicts: [] })),
      ]);

      if (statusRes) setStatusData(statusRes);
      if (historyRes?.history) setHistoryData(historyRes.history);
      if (conflictsRes?.conflicts) setConflictsData(conflictsRes.conflicts);
    } catch (err) {
      setError(err.message || 'Unable to load evolution data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const handleUpdateSubmit = async (e) => {
    e.preventDefault();
    if (!updateForm.subject || !updateForm.predicate || !updateForm.object) return;
    setLoading(true);
    setError(null);
    try {
      const res = await evolutionService.updateKnowledge(updateForm);
      if (res?.evolution_result) {
        setUpdateResult(res.evolution_result);
        fetchDashboardData();
      }
    } catch (err) {
      setError(err.message || 'Unable to evaluate knowledge update.');
    } finally {
      setLoading(false);
    }
  };

  const handleConflictResolve = async (conflictId, winningClaimId) => {
    setLoading(true);
    setError(null);
    try {
      await evolutionService.resolveConflictFeedback(conflictId, winningClaimId, 'Manual review selection');
      fetchDashboardData();
    } catch (err) {
      setError(err.message || 'Unable to resolve conflict.');
    } finally {
      setLoading(false);
    }
  };

  const handleAdaptiveQuery = async (e) => {
    e.preventDefault();
    if (!retrievalQuery) return;
    setLoading(true);
    setError(null);
    try {
      const res = await evolutionService.adaptiveQuery({
        query: retrievalQuery,
        top_k: 5,
        include_historical: includeHistorical,
        ...weights,
      });
      if (res?.adaptive_retrieval) {
        setRetrievalResults(res.adaptive_retrieval);
      }
    } catch (err) {
      setError(err.message || 'Unable to run adaptive retrieval.');
    } finally {
      setLoading(false);
    }
  };

  const getDecisionBadge = (decision) => {
    switch (decision) {
      case 'ADD':
        return (
          <span className="px-2.5 py-1 rounded-md text-xs font-bold bg-emerald-50 text-emerald-700 border border-emerald-200 inline-flex items-center gap-1">
            <PlusCircle className="w-3.5 h-3.5" /> ADD
          </span>
        );
      case 'UPDATE':
        return (
          <span className="px-2.5 py-1 rounded-md text-xs font-bold bg-blue-50 text-blue-700 border border-blue-200 inline-flex items-center gap-1">
            <RefreshCw className="w-3.5 h-3.5" /> UPDATE
          </span>
        );
      case 'REPLACE':
        return (
          <span className="px-2.5 py-1 rounded-md text-xs font-bold bg-amber-50 text-amber-700 border border-amber-200 inline-flex items-center gap-1">
            <GitMerge className="w-3.5 h-3.5" /> REPLACE
          </span>
        );
      case 'ARCHIVE':
        return (
          <span className="px-2.5 py-1 rounded-md text-xs font-bold bg-purple-50 text-purple-700 border border-purple-200 inline-flex items-center gap-1">
            <Archive className="w-3.5 h-3.5" /> ARCHIVE
          </span>
        );
      default:
        return (
          <span className="px-2.5 py-1 rounded-md text-xs font-bold bg-red-50 text-red-700 border border-red-200 inline-flex items-center gap-1">
            <XCircle className="w-3.5 h-3.5" /> REJECT
          </span>
        );
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="glass-panel p-6 rounded-2xl flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-[var(--accent-soft)] border border-[var(--accent-border)] flex items-center justify-center">
            <GitMerge className="w-6 h-6 text-[var(--accent-primary)]" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-[var(--text-primary)]">Dynamic Knowledge Evolution</h1>
            <p className="text-sm text-[var(--text-secondary)] mt-0.5">
              Evaluate incoming facts, resolve contradictions, track temporal aging, and run 4-factor adaptive retrieval
            </p>
          </div>
        </div>
        <button
          onClick={fetchDashboardData}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 btn-secondary rounded-xl text-sm font-semibold self-start md:self-auto"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin text-[var(--accent-primary)]' : ''}`} />
          Refresh Data
        </button>
      </div>

      {error && <ErrorCard title="Action Could Not Be Completed" message={error} onRetry={fetchDashboardData} />}

      {/* Tabs */}
      <div className="flex flex-wrap border-b border-[var(--border-color)] gap-1">
        {[
          { id: 'overview', label: 'Overview', icon: Layers },
          { id: 'evolve', label: 'Evolve Knowledge', icon: PlusCircle },
          { id: 'conflicts', label: `Resolve Conflicts (${conflictsData.length})`, icon: AlertTriangle },
          { id: 'retrieval', label: 'Adaptive Retrieval', icon: Sliders },
          { id: 'history', label: 'Evolution History', icon: Clock },
        ].map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              onClick={() => handleTabChange(tab.id)}
              className={`flex items-center gap-2 px-4 py-3 font-semibold text-sm transition-all rounded-t-xl border-b-2 ${
                activeTab === tab.id
                  ? 'border-[var(--accent-primary)] text-[var(--accent-primary)] bg-[var(--bg-card)]'
                  : 'border-transparent text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)]'
              }`}
            >
              <Icon className="w-4 h-4" /> {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab 1: Overview */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-5 gap-4">
            {[
              { title: 'ADD Decisions', count: statusData?.decisions_summary?.ADD || 0, color: 'text-emerald-600' },
              { title: 'UPDATE Decisions', count: statusData?.decisions_summary?.UPDATE || 0, color: 'text-blue-600' },
              { title: 'REPLACE Decisions', count: statusData?.decisions_summary?.REPLACE || 0, color: 'text-amber-600' },
              { title: 'ARCHIVE Decisions', count: statusData?.decisions_summary?.ARCHIVE || 0, color: 'text-purple-600' },
              {
                title: 'Active Conflicts',
                count: conflictsData.filter((c) => c.resolution_status === 'UNRESOLVED').length,
                color: 'text-red-600',
              },
            ].map((card, i) => (
              <div key={i} className="glass-panel p-4 rounded-xl">
                <span className="text-xs font-medium text-[var(--text-secondary)] uppercase tracking-wider">
                  {card.title}
                </span>
                <p className={`text-2xl font-bold ${card.color} mt-1 font-mono`}>{card.count}</p>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="glass-panel p-6 rounded-2xl space-y-4">
              <h2 className="text-base font-bold text-[var(--text-primary)] flex items-center gap-2">
                <Activity className="w-5 h-5 text-[var(--accent-primary)]" /> Knowledge Evolution Capabilities
              </h2>
              <ul className="space-y-3">
                {[
                  {
                    name: 'Adaptive Knowledge Evolution',
                    desc: 'Evaluates new claims and chooses ADD, UPDATE, REPLACE, ARCHIVE, or REJECT.',
                  },
                  {
                    name: 'Conflict Resolution',
                    desc: 'Detects contradicting claims and resolves them while preserving superseded history.',
                  },
                  {
                    name: 'Trust & Confidence Scoring',
                    desc: 'Evaluates source reliability, freshness, supporting evidence, graph agreement, and relevance.',
                  },
                  {
                    name: 'Temporal Knowledge Aging',
                    desc: 'Applies time-based freshness decay and flags outdated or archived facts.',
                  },
                  {
                    name: 'Adaptive Retrieval',
                    desc: 'Ranks retrieved knowledge using vector similarity, graph context, trust, and freshness.',
                  },
                ].map((e, idx) => (
                  <li key={idx} className="p-3 rounded-xl surface-secondary">
                    <h3 className="text-sm font-bold text-[var(--text-primary)]">{e.name}</h3>
                    <p className="text-xs text-[var(--text-secondary)] mt-0.5">{e.desc}</p>
                  </li>
                ))}
              </ul>
            </div>

            <div className="glass-panel p-6 rounded-2xl space-y-4">
              <h2 className="text-base font-bold text-[var(--text-primary)] flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-[var(--accent-primary)]" /> Evolution Policies &amp; Aging Rules
              </h2>
              <div className="space-y-3 text-xs">
                <div className="p-3 rounded-xl surface-secondary flex justify-between items-center">
                  <span className="text-[var(--text-secondary)]">Default Conflict Policy</span>
                  <span className="text-[var(--accent-primary)] font-semibold">
                    {statusData?.configuration?.default_conflict_policy || 'WEIGHTED_HYBRID'}
                  </span>
                </div>
                <div className="p-3 rounded-xl surface-secondary flex justify-between items-center">
                  <span className="text-[var(--text-secondary)]">Freshness Decay Rate</span>
                  <span className="text-emerald-600 font-mono font-semibold">
                    &lambda; = {statusData?.configuration?.lambda_decay ?? 0.01}
                  </span>
                </div>
                <div className="p-3 rounded-xl surface-secondary flex justify-between items-center">
                  <span className="text-[var(--text-secondary)]">Outdated Age Threshold</span>
                  <span className="text-amber-600 font-semibold">
                    {statusData?.configuration?.outdated_threshold_days ?? 180} days
                  </span>
                </div>
                <div className="p-3 rounded-xl surface-secondary flex justify-between items-center">
                  <span className="text-[var(--text-secondary)]">Archive Age Threshold</span>
                  <span className="text-purple-600 font-semibold">
                    {statusData?.configuration?.archive_threshold_days ?? 365} days
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Evolve Knowledge */}
      {activeTab === 'evolve' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <form onSubmit={handleUpdateSubmit} className="glass-panel p-6 rounded-2xl space-y-4">
            <h2 className="text-base font-bold text-[var(--text-primary)] flex items-center gap-2">
              <PlusCircle className="w-5 h-5 text-[var(--accent-primary)]" /> Submit Fact Triple for Evolution
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="text-xs font-semibold text-[var(--text-secondary)]">Subject Entity</label>
                <input
                  type="text"
                  placeholder="e.g. GraphRAG"
                  value={updateForm.subject}
                  onChange={(e) => setUpdateForm({ ...updateForm, subject: e.target.value })}
                  className="w-full mt-1 p-2.5 app-input rounded-xl text-xs"
                  required
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-[var(--text-secondary)]">Predicate</label>
                <input
                  type="text"
                  placeholder="e.g. uses"
                  value={updateForm.predicate}
                  onChange={(e) => setUpdateForm({ ...updateForm, predicate: e.target.value })}
                  className="w-full mt-1 p-2.5 app-input rounded-xl text-xs"
                  required
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-[var(--text-secondary)]">Object Entity</label>
                <input
                  type="text"
                  placeholder="e.g. Neo4j"
                  value={updateForm.object}
                  onChange={(e) => setUpdateForm({ ...updateForm, object: e.target.value })}
                  className="w-full mt-1 p-2.5 app-input rounded-xl text-xs"
                  required
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="text-xs font-semibold text-[var(--text-secondary)]">Source Document / Origin</label>
                <input
                  type="text"
                  value={updateForm.source}
                  onChange={(e) => setUpdateForm({ ...updateForm, source: e.target.value })}
                  className="w-full mt-1 p-2.5 app-input rounded-xl text-xs"
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-[var(--text-secondary)]">Source Reliability Type</label>
                <select
                  value={updateForm.source_type}
                  onChange={(e) => setUpdateForm({ ...updateForm, source_type: e.target.value })}
                  className="w-full mt-1 p-2.5 app-input rounded-xl text-xs"
                >
                  <option value="peer_reviewed_journal">Peer Reviewed Journal (0.95)</option>
                  <option value="official_doc">Official Document (0.90)</option>
                  <option value="verified_database">Verified Database (0.85)</option>
                  <option value="news_article">News Article (0.70)</option>
                  <option value="user_input">User Input (0.60)</option>
                  <option value="blog_post">Blog Post (0.50)</option>
                </select>
              </div>
            </div>

            <div>
              <label className="text-xs font-semibold text-[var(--text-secondary)]">
                Context Supporting Text Chunk
              </label>
              <textarea
                rows={3}
                placeholder="Optional text chunk providing contextual evidence for this claim..."
                value={updateForm.context_chunk}
                onChange={(e) => setUpdateForm({ ...updateForm, context_chunk: e.target.value })}
                className="w-full mt-1 p-2.5 app-input rounded-xl text-xs"
              />
            </div>

            <button type="submit" disabled={loading} className="w-full py-3 btn-primary rounded-xl font-bold text-sm">
              {loading ? 'Evaluating Evolution...' : 'Evaluate & Update Knowledge Graph'}
            </button>
          </form>

          {/* Result Card */}
          <div className="glass-panel p-6 rounded-2xl space-y-4">
            <h2 className="text-base font-bold text-[var(--text-primary)] flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-[var(--accent-primary)]" /> Evaluation Output Result
            </h2>
            {updateResult ? (
              <div className="space-y-4">
                <div className="flex items-center justify-between p-3 rounded-xl surface-secondary">
                  <span className="text-xs font-semibold text-[var(--text-secondary)]">Decision Outcome:</span>
                  {getDecisionBadge(updateResult.decision)}
                </div>
                <div className="p-3 rounded-xl surface-secondary">
                  <span className="text-xs font-semibold text-[var(--text-secondary)] block mb-1">Reasoning:</span>
                  <p className="text-xs text-[var(--text-primary)] leading-relaxed">{updateResult.reasoning}</p>
                </div>
                {updateResult.trust_breakdown && (
                  <div className="p-3 rounded-xl surface-secondary space-y-2">
                    <div className="flex justify-between items-center text-xs">
                      <span className="text-[var(--text-secondary)]">System Trust Score:</span>
                      <span className="font-bold text-[var(--accent-primary)]">
                        {updateResult.trust_breakdown.score_percentage ||
                          updateResult.trust_breakdown.overall_trust_score}
                      </span>
                    </div>
                    <p className="text-[11px] text-[var(--text-secondary)] italic">
                      {updateResult.trust_breakdown.interpretation}
                    </p>
                  </div>
                )}
              </div>
            ) : (
              <div className="p-12 text-center text-[var(--text-secondary)] text-xs italic border border-dashed border-[var(--border-color)] rounded-xl">
                Submit a fact triple to see real-time evolution decision, trust evaluation, and incremental update output.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 3: Conflict Center */}
      {activeTab === 'conflicts' && (
        <div className="space-y-4">
          <div
            className="p-4 rounded-xl border text-xs flex items-center gap-2"
            style={{
              backgroundColor: 'var(--badge-warn-bg)',
              borderColor: 'var(--badge-warn-border)',
              color: 'var(--badge-warn-text)',
            }}
          >
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span>
              Contradiction detection identifies competing claims (same Subject + Predicate with differing Objects).
              Apply resolution policies or manual overrides below.
            </span>
          </div>

          {conflictsData.length === 0 ? (
            <div className="p-12 text-center text-[var(--text-secondary)] text-xs glass-panel rounded-2xl">
              No conflicting knowledge claims currently detected in the system.
            </div>
          ) : (
            <div className="space-y-4">
              {conflictsData.map((conflict, i) => (
                <div key={i} className="glass-panel p-5 rounded-2xl space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-mono text-[var(--accent-primary)] font-semibold">
                      {conflict.conflict_id}
                    </span>
                    <span
                      className={`px-2.5 py-0.5 rounded text-[11px] font-bold border ${
                        conflict.resolution_status.startsWith('RESOLVED')
                          ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                          : 'bg-red-50 text-red-700 border-red-200'
                      }`}
                    >
                      {conflict.resolution_status}
                    </span>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="p-3 rounded-xl surface-secondary">
                      <span className="text-[11px] font-semibold text-[var(--text-secondary)]">Claim A (Existing)</span>
                      <p className="text-xs font-mono text-[var(--text-primary)] mt-1">
                        {conflict.claim_a?.subject} {conflict.claim_a?.predicate}{' '}
                        <strong className="text-amber-700">{conflict.claim_a?.object}</strong>
                      </p>
                      <span className="text-[10px] text-[var(--text-secondary)] mt-1 block">
                        Source: {conflict.claim_a?.source} | Timestamp: {conflict.claim_a?.timestamp}
                      </span>
                    </div>

                    <div className="p-3 rounded-xl surface-secondary">
                      <span className="text-[11px] font-semibold text-[var(--text-secondary)]">Claim B (Incoming)</span>
                      <p className="text-xs font-mono text-[var(--text-primary)] mt-1">
                        {conflict.claim_b?.subject} {conflict.claim_b?.predicate}{' '}
                        <strong className="text-[var(--accent-primary)]">{conflict.claim_b?.object}</strong>
                      </p>
                      <span className="text-[10px] text-[var(--text-secondary)] mt-1 block">
                        Source: {conflict.claim_b?.source} | Timestamp: {conflict.claim_b?.timestamp}
                      </span>
                    </div>
                  </div>

                  {conflict.resolution_status === 'UNRESOLVED' && (
                    <div className="flex gap-2 pt-2">
                      <button
                        onClick={() => handleConflictResolve(conflict.conflict_id, conflict.claim_a?.id)}
                        className="px-3 py-1.5 bg-amber-50 hover:bg-amber-100 text-amber-800 rounded-lg text-xs font-semibold border border-amber-200"
                      >
                        Keep Claim A
                      </button>
                      <button
                        onClick={() => handleConflictResolve(conflict.conflict_id, conflict.claim_b?.id)}
                        className="px-3 py-1.5 btn-primary rounded-lg text-xs font-semibold"
                      >
                        Accept Claim B (Replace)
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 4: 4-Factor Adaptive Retrieval */}
      {activeTab === 'retrieval' && (
        <div className="space-y-6">
          <form onSubmit={handleAdaptiveQuery} className="glass-panel p-6 rounded-2xl space-y-4">
            <h2 className="text-base font-bold text-[var(--text-primary)] flex items-center gap-2">
              <Sliders className="w-5 h-5 text-[var(--accent-primary)]" /> 4-Factor Adaptive Retrieval Configuration
            </h2>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 surface-secondary p-4 rounded-xl font-mono text-xs">
              <div>
                <label className="text-[var(--text-primary)] font-semibold block mb-1">
                  Vector Weight: {weights.vector_weight}
                </label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={weights.vector_weight}
                  onChange={(e) => setWeights({ ...weights, vector_weight: parseFloat(e.target.value) })}
                  className="w-full accent-[var(--accent-primary)]"
                />
              </div>
              <div>
                <label className="text-[var(--text-primary)] font-semibold block mb-1">
                  Graph Weight: {weights.graph_weight}
                </label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={weights.graph_weight}
                  onChange={(e) => setWeights({ ...weights, graph_weight: parseFloat(e.target.value) })}
                  className="w-full accent-[var(--accent-primary)]"
                />
              </div>
              <div>
                <label className="text-[var(--text-primary)] font-semibold block mb-1">
                  Trust Weight: {weights.trust_weight}
                </label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={weights.trust_weight}
                  onChange={(e) => setWeights({ ...weights, trust_weight: parseFloat(e.target.value) })}
                  className="w-full accent-[var(--accent-primary)]"
                />
              </div>
              <div>
                <label className="text-[var(--text-primary)] font-semibold block mb-1">
                  Freshness Weight: {weights.freshness_weight}
                </label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={weights.freshness_weight}
                  onChange={(e) => setWeights({ ...weights, freshness_weight: parseFloat(e.target.value) })}
                  className="w-full accent-[var(--accent-primary)]"
                />
              </div>
            </div>

            <div className="flex items-center gap-3">
              <input
                type="checkbox"
                id="hist"
                checked={includeHistorical}
                onChange={(e) => setIncludeHistorical(e.target.checked)}
                className="w-4 h-4 rounded border-[var(--border-strong)] accent-[var(--accent-primary)]"
              />
              <label htmlFor="hist" className="text-xs text-[var(--text-primary)] font-semibold">
                Include Superseded &amp; Archived Historical Knowledge
              </label>
            </div>

            <div className="flex flex-col sm:flex-row gap-2">
              <input
                type="text"
                placeholder="Enter query string for 4-factor adaptive retrieval..."
                value={retrievalQuery}
                onChange={(e) => setRetrievalQuery(e.target.value)}
                className="flex-1 p-3 app-input rounded-xl text-xs"
                required
              />
              <button
                type="submit"
                disabled={loading}
                className="px-6 py-3 btn-primary font-bold text-xs rounded-xl flex items-center justify-center gap-2"
              >
                <Search className="w-4 h-4" /> Adaptive Query
              </button>
            </div>
          </form>

          {retrievalResults && (
            <div className="glass-panel p-6 rounded-2xl space-y-4">
              <h3 className="text-sm font-bold text-[var(--text-primary)]">
                Adaptive Retrieval Results ({retrievalResults.results?.length || 0} Ranked Items)
              </h3>
              <div className="space-y-3">
                {retrievalResults.results?.map((res, idx) => (
                  <div key={idx} className="p-4 rounded-xl surface-secondary space-y-2">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-[var(--text-primary)]">
                        {res.id || `Result Chunk #${idx + 1}`}
                      </span>
                      <span className="font-bold text-[var(--accent-primary)] font-mono">
                        Final Score: {res.final_adaptive_score}
                      </span>
                    </div>
                    <p className="text-xs text-[var(--text-secondary)]">{res.document}</p>
                    <div className="flex flex-wrap gap-4 text-[10px] text-[var(--text-secondary)] font-mono pt-1 border-t border-[var(--border-color)]">
                      <span>Vector: {res.vector_score}</span>
                      <span>Graph: {res.graph_score}</span>
                      <span>Trust: {res.trust_score}</span>
                      <span>Freshness: {res.freshness_score}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab 5: Audit History */}
      {activeTab === 'history' && (
        <div className="glass-panel p-6 rounded-2xl space-y-4">
          <h2 className="text-base font-bold text-[var(--text-primary)] flex items-center gap-2">
            <Clock className="w-5 h-5 text-[var(--accent-primary)]" /> Knowledge Evolution Audit Log History
          </h2>
          {historyData.length === 0 ? (
            <div className="p-8 text-center text-xs text-[var(--text-secondary)]">
              No evolution audit records logged yet.
            </div>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-[var(--border-color)]">
              <table className="w-full text-left text-xs text-[var(--text-primary)] font-mono">
                <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)] uppercase text-[10px]">
                  <tr>
                    <th className="p-3">Claim ID</th>
                    <th className="p-3">Decision</th>
                    <th className="p-3">Reasoning</th>
                    <th className="p-3">Trust Score</th>
                    <th className="p-3">Timestamp</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-color)]">
                  {historyData.map((h, i) => (
                    <tr key={i} className="hover:bg-[var(--bg-hover)]">
                      <td className="p-3 text-[var(--accent-primary)]">{h.claim_id}</td>
                      <td className="p-3">{getDecisionBadge(h.decision)}</td>
                      <td className="p-3 text-[var(--text-primary)] max-w-xs truncate">{h.reasoning}</td>
                      <td className="p-3 text-emerald-600">{h.trust_breakdown?.score_percentage || '85.0%'}</td>
                      <td className="p-3 text-[var(--text-secondary)]">{h.timestamp}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
