import React, { useState, useEffect, useCallback } from 'react';
import { Network, GitFork, GitPullRequest, Search, RefreshCw, Sparkles } from 'lucide-react';
import { getKnowledgeGraph, syncGraphFromDocuments } from '../services/graphService';
import { GraphViewer } from '../components/GraphViewer/GraphViewer';
import { SkeletonLoader } from '../components/Loading/SkeletonLoader';
import { ErrorCard } from '../components/ErrorState/ErrorCard';

export const KnowledgeGraph = () => {
  const [graphData, setGraphData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [syncMessage, setSyncMessage] = useState(null);
  const [error, setError] = useState(null);
  const [queryEntity, setQueryEntity] = useState('');
  const [entityType, setEntityType] = useState('');
  const [sourceDocument, setSourceDocument] = useState('');

  const fetchGraph = useCallback(
    async (entity = '', typeFilter = '', docFilter = '') => {
      setLoading(true);
      setError(null);
      try {
        const data = await getKnowledgeGraph(entity, typeFilter, docFilter);
        setGraphData(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    fetchGraph('', '', '');
  }, [fetchGraph]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    fetchGraph(queryEntity, entityType, sourceDocument);
  };

  const handleSyncDocuments = async () => {
    setSyncing(true);
    setSyncMessage(null);
    setError(null);
    try {
      const res = await syncGraphFromDocuments(sourceDocument);
      const count = res?.semantic_edges_merged ?? 0;
      const docs = res?.documents_synced ?? 0;
      setSyncMessage(
        res?.persisted === false
          ? `Neo4j is offline: extracted ${count} relationships across ${docs} document(s) in temporary memory only (not persisted).`
          : `Persisted ${count} relationships across ${docs} document(s) into Neo4j.`
      );
      await fetchGraph(queryEntity, entityType, sourceDocument);
    } catch (err) {
      setError(err.message || 'Unable to extract Knowledge Graph triples.');
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-extrabold text-[var(--text-primary)] tracking-tight flex items-center gap-2">
            <Network className="w-6 h-6 text-[var(--accent-primary)]" />
            Knowledge Graph Explorer
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Explore document-grounded entities and directed relationships stored in Neo4j.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 self-start sm:self-auto">
          <button
            type="button"
            onClick={handleSyncDocuments}
            disabled={syncing}
            className="px-3.5 py-2 rounded-xl btn-primary text-xs font-semibold flex items-center gap-1.5 disabled:opacity-60"
          >
            <Sparkles className={`w-4 h-4 ${syncing ? 'animate-spin' : ''}`} />
            <span>{syncing ? 'Extracting Graph...' : 'Extract Graph from PDFs'}</span>
          </button>

          <button
            type="button"
            onClick={() => fetchGraph(queryEntity, entityType, sourceDocument)}
            className="px-3.5 py-2 rounded-xl btn-secondary text-xs font-semibold flex items-center gap-1.5"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin text-[var(--accent-primary)]' : ''}`} />
            <span>Reload Graph</span>
          </button>
        </div>
      </div>

      {graphData && !loading && (
        <div
          className="px-4 py-2 rounded-xl border text-xs flex items-center justify-between"
          style={
            graphData.persisted
              ? {
                  backgroundColor: 'var(--badge-success-bg)',
                  borderColor: 'var(--badge-success-border)',
                  color: 'var(--badge-success-text)',
                }
              : {
                  backgroundColor: 'var(--badge-warn-bg)',
                  borderColor: 'var(--badge-warn-border)',
                  color: 'var(--badge-warn-text)',
                }
          }
        >
          <span className="font-semibold">
            {graphData.persisted
              ? `Storage: Persistent Neo4j Database (${graphData.source})`
              : 'Storage: Temporary In-Memory Fallback (Neo4j offline — changes are not persisted)'}
          </span>
        </div>
      )}

      {syncMessage && (
        <div
          className="px-4 py-2.5 rounded-xl border text-xs font-medium"
          style={{
            backgroundColor: 'var(--badge-success-bg)',
            borderColor: 'var(--badge-success-border)',
            color: 'var(--badge-success-text)',
          }}
        >
          {syncMessage}
        </div>
      )}

      {/* Stats & Filters Bar */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="glass-panel p-4 rounded-xl flex items-center gap-3">
          <div className="p-2.5 rounded-lg bg-[var(--accent-soft)] text-[var(--accent-primary)] border border-[var(--accent-border)]">
            <GitFork className="w-5 h-5" />
          </div>
          <div>
            <span className="text-[10px] uppercase font-semibold text-[var(--text-secondary)]">
              Graph Nodes
            </span>
            <p className="text-xl font-extrabold text-[var(--text-primary)] font-mono">
              {graphData?.total_nodes ?? '—'}
            </p>
          </div>
        </div>

        <div className="glass-panel p-4 rounded-xl flex items-center gap-3">
          <div className="p-2.5 rounded-lg bg-indigo-50 text-indigo-600 border border-indigo-200">
            <GitPullRequest className="w-5 h-5" />
          </div>
          <div>
            <span className="text-[10px] uppercase font-semibold text-[var(--text-secondary)]">
              Semantic Edges
            </span>
            <p className="text-xl font-extrabold text-[var(--text-primary)] font-mono">
              {graphData?.total_edges ?? '—'}
            </p>
          </div>
        </div>

        <select
          value={entityType}
          onChange={(e) => {
            const val = e.target.value;
            setEntityType(val);
            fetchGraph(queryEntity, val, sourceDocument);
          }}
          aria-label="Filter graph by entity type"
          className="app-input rounded-xl px-3 py-2.5 text-xs"
        >
          <option value="">All Entity Types</option>
          {(graphData?.entity_types || []).map((etype) => (
            <option key={etype} value={etype}>
              {etype}
            </option>
          ))}
        </select>

        <select
          value={sourceDocument}
          onChange={(e) => {
            const val = e.target.value;
            setSourceDocument(val);
            fetchGraph(queryEntity, entityType, val);
          }}
          aria-label="Filter graph by source document"
          className="app-input rounded-xl px-3 py-2.5 text-xs"
        >
          <option value="">All Source Documents</option>
          {(graphData?.source_documents || []).map((doc) => (
            <option key={doc} value={doc}>
              {doc}
            </option>
          ))}
        </select>

        <form onSubmit={handleSearchSubmit} className="flex items-center">
          <div className="relative w-full">
            <Search className="w-4 h-4 text-[var(--text-secondary)] absolute left-3 top-3" />
            <input
              type="text"
              placeholder="Filter entity or relation..."
              value={queryEntity}
              onChange={(e) => setQueryEntity(e.target.value)}
              className="w-full app-input rounded-xl pl-9 pr-20 py-2.5 text-xs"
            />
            <button
              type="submit"
              className="absolute right-1.5 top-1.5 px-3 py-1 btn-primary font-semibold text-xs rounded-lg"
            >
              Search
            </button>
          </div>
        </form>
      </div>

      {/* Main Graph Renderer */}
      {loading ? (
        <SkeletonLoader count={1} />
      ) : error ? (
        <ErrorCard
          title="Unable to load Knowledge Graph"
          message={error}
          onRetry={() => fetchGraph(queryEntity, entityType, sourceDocument)}
        />
      ) : (
        <GraphViewer data={graphData} />
      )}
    </div>
  );
};
