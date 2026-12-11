import React from 'react';
import { FileText, Layers, GitFork, Clock, CheckCircle2 } from 'lucide-react';

export const DocumentCard = ({ doc }) => {
  const entityCount = typeof doc.entities_extracted === 'number'
    ? doc.entities_extracted
    : 'Unavailable';

  return (
    <div className="glass-panel-interactive p-4 rounded-xl flex flex-col justify-between">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-3 min-w-0">
          <div className="p-2.5 rounded-xl bg-[var(--accent-soft)] border border-[var(--accent-border)] text-[var(--accent-primary)] shrink-0">
            <FileText className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <h4 className="font-bold text-sm text-[var(--text-primary)] truncate max-w-[200px] sm:max-w-[260px]">
              {doc.filename}
            </h4>
            <p className="text-[11px] text-[var(--text-secondary)] mt-0.5 flex items-center gap-1">
              <Clock className="w-3 h-3 text-[var(--text-muted)]" />
              {doc.upload_date ? `Uploaded ${new Date(doc.upload_date).toLocaleDateString()}` : 'Indexed in library'}
            </p>
          </div>
        </div>

        <span
          className="px-2 py-0.5 rounded-full text-[10px] font-semibold border flex items-center gap-1 shrink-0"
          style={{
            backgroundColor: 'var(--badge-success-bg)',
            color: 'var(--badge-success-text)',
            borderColor: 'var(--badge-success-border)',
          }}
        >
          <CheckCircle2 className="w-3 h-3" />
          {doc.status || 'Indexed'}
        </span>
      </div>

      <div className="mt-4 pt-3 border-t border-[var(--border-color)] grid grid-cols-2 gap-2 text-xs">
        <div className="flex items-center gap-2 text-[var(--text-secondary)]">
          <Layers className="w-4 h-4 text-[var(--accent-primary)]" />
          <span>
            Chunks: <strong className="text-[var(--text-primary)] font-mono">{doc.chunks_processed ?? 'Unavailable'}</strong>
          </span>
        </div>
        <div className="flex items-center gap-2 text-[var(--text-secondary)]">
          <GitFork className="w-4 h-4 text-purple-600" />
          <span>
            Entities: <strong className="text-[var(--text-primary)] font-mono">{entityCount}</strong>
          </span>
        </div>
      </div>
    </div>
  );
};
