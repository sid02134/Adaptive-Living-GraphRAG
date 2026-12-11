import React, { useState } from 'react';
import { FileText, ChevronDown, ChevronUp, Layers } from 'lucide-react';

export const SourceCard = ({ citation, source }) => {
  const [expanded, setExpanded] = useState(false);

  const citationId = citation?.citation_id || source?.citation_id || '[Ref]';
  const sourceFile = citation?.source_file || source?.source_file || source?.filename || 'Document.pdf';
  const pageNumber = citation?.page_number || source?.page_number;
  const chunkId = citation?.chunk_id || source?.chunk_id || 'chunk_001';
  const score = citation?.relevance_score ?? source?.score ?? source?.relevance_score ?? 0.85;
  const content = source?.chunk_text || source?.content || citation?.formatted_citation || 'Retrieved excerpt preview.';

  const relevancePercentage = Math.round(score > 1 ? score : score * 100);

  return (
    <div className="glass-panel rounded-xl p-3.5 text-xs">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <span className="px-2 py-0.5 rounded font-mono font-bold text-[11px] bg-[var(--accent-soft)] text-[var(--accent-primary)] border border-[var(--accent-border)]">
            {citationId}
          </span>
          <span className="font-semibold text-[var(--text-primary)] truncate flex items-center gap-1">
            <FileText className="w-3.5 h-3.5 text-[var(--accent-primary)] shrink-0" />
            {sourceFile}{pageNumber ? `, Page ${pageNumber}` : ''}
          </span>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <span
            className="font-mono text-[11px] font-bold px-2 py-0.5 rounded border"
            style={{
              backgroundColor: 'var(--badge-success-bg)',
              color: 'var(--badge-success-text)',
              borderColor: 'var(--badge-success-border)',
            }}
          >
            {relevancePercentage}% Match
          </span>
          <button
            type="button"
            onClick={() => setExpanded(!expanded)}
            className="p-1 rounded text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)]"
          >
            {expanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </button>
        </div>
      </div>

      <div className="mt-2 flex items-center gap-3 text-[11px] text-[var(--text-secondary)]">
        <span className="flex items-center gap-1 font-mono">
          <Layers className="w-3 h-3 text-purple-600" />
          Chunk: {chunkId}
        </span>
      </div>

      {expanded && (
        <div className="mt-3 pt-3 border-t border-[var(--border-color)] bg-[var(--bg-secondary)] p-3 rounded-lg text-[var(--text-primary)] font-mono text-[11px] leading-relaxed whitespace-pre-wrap">
          {content}
        </div>
      )}
    </div>
  );
};
