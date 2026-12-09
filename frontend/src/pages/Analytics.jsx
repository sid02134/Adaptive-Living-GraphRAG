import React, { useState, useEffect } from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import { BarChart3, GitMerge, AlertTriangle, CheckCircle2, MessageSquare } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { evolutionService } from '../services/evolutionService';
import { MetricCard } from '../components/MetricCard/MetricCard';
import { SkeletonLoader } from '../components/Loading/SkeletonLoader';
import { EmptyState } from '../components/EmptyState/EmptyState';
import { ErrorCard } from '../components/ErrorState/ErrorCard';

export const Analytics = () => {
  const { queryHistory } = useApp();
  const [statusData, setStatusData] = useState(null);
  const [conflictsData, setConflictsData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchInsights = async () => {
    setLoading(true);
    setError(null);
    try {
      const [statusRes, conflictsRes] = await Promise.all([
        evolutionService.getStatus(),
        evolutionService.getConflicts(),
      ]);
      setStatusData(statusRes);
      setConflictsData(conflictsRes?.conflicts || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInsights();
  }, []);

  const summary = statusData?.decisions_summary || {};
  const totalDecisions = Object.values(summary).reduce((acc, v) => acc + (Number(v) || 0), 0);
  const resolvedConflicts = conflictsData.filter(
    (c) => c.resolution_status && c.resolution_status !== 'UNRESOLVED'
  ).length;
  const unresolvedConflicts = conflictsData.length - resolvedConflicts;

  const decisionChartData = [
    { name: 'ADD', count: summary.ADD || 0 },
    { name: 'UPDATE', count: summary.UPDATE || 0 },
    { name: 'REPLACE', count: summary.REPLACE || 0 },
    { name: 'ARCHIVE', count: summary.ARCHIVE || 0 },
    { name: 'REJECT', count: summary.REJECT || 0 },
  ];

  const sessionTrustChartData = queryHistory
    .slice(0, 8)
    .reverse()
    .map((item, idx) => ({
      name: `Q${idx + 1}`,
      trust: item.trust_percentage,
    }));

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-extrabold text-slate-100 tracking-tight flex items-center gap-2">
          <BarChart3 className="w-6 h-6 text-purple-400" />
          Knowledge Insights
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Activity summary from recorded knowledge evolution decisions, conflict resolutions, and your session AI queries.
        </p>
      </div>

      {loading ? (
        <SkeletonLoader count={2} />
      ) : error ? (
        <ErrorCard title="Unable to load knowledge insights" message={error} onRetry={fetchInsights} />
      ) : (
        <>
          {/* Real Count Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <MetricCard
              title="Evolution Decisions"
              value={totalDecisions}
              unit="Records"
              subtitle="Logged knowledge updates"
              icon={GitMerge}
              color="cyan"
            />
            <MetricCard
              title="Resolved Conflicts"
              value={resolvedConflicts}
              unit="Cases"
              subtitle="Handled by policy or review"
              icon={CheckCircle2}
              color="emerald"
            />
            <MetricCard
              title="Pending Conflicts"
              value={unresolvedConflicts}
              unit="Open"
              subtitle="Awaiting manual review"
              icon={AlertTriangle}
              color="amber"
            />
            <MetricCard
              title="Session AI Queries"
              value={queryHistory.length}
              unit="Asked"
              subtitle="Evaluated in this session"
              icon={MessageSquare}
              color="indigo"
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Recorded Evolution Decisions Bar Chart */}
            <div className="glass-panel p-6 rounded-2xl border border-slate-800 space-y-4">
              <h3 className="font-bold text-sm text-slate-200">Knowledge Evolution Decisions</h3>
              {totalDecisions === 0 ? (
                <EmptyState
                  title="No evolution decisions recorded yet"
                  message="Submit a knowledge claim in Knowledge Evolution to see decision counts."
                  icon={GitMerge}
                />
              ) : (
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={decisionChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                      <XAxis dataKey="name" stroke="#94A3B8" fontSize={11} />
                      <YAxis stroke="#94A3B8" fontSize={11} allowDecimals={false} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#0F172A',
                          borderColor: '#1E293B',
                          borderRadius: '12px',
                          color: '#F8FAFC',
                        }}
                      />
                      <Bar dataKey="count" fill="#6366F1" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            {/* Session AI Chat Trust Scores */}
            <div className="glass-panel p-6 rounded-2xl border border-slate-800 space-y-4">
              <h3 className="font-bold text-sm text-slate-200">Session Query Trust Scores (%)</h3>
              {sessionTrustChartData.length === 0 ? (
                <EmptyState
                  title="No session AI queries yet"
                  message="Ask questions in AI Chat to plot real-time trust scores for your session."
                  icon={MessageSquare}
                />
              ) : (
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={sessionTrustChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                      <XAxis dataKey="name" stroke="#94A3B8" fontSize={11} />
                      <YAxis domain={[0, 100]} stroke="#94A3B8" fontSize={11} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#0F172A',
                          borderColor: '#1E293B',
                          borderRadius: '12px',
                          color: '#F8FAFC',
                        }}
                      />
                      <Bar dataKey="trust" fill="#38BDF8" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
};
