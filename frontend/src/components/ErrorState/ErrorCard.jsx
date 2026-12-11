import React from 'react';
import { AlertCircle, RefreshCw } from 'lucide-react';

export const ErrorCard = ({ title = 'Failed to load data', message, onRetry }) => {
  return (
    <div
      className="p-6 rounded-2xl border text-center flex flex-col items-center justify-center space-y-3"
      style={{
        backgroundColor: 'var(--badge-danger-bg)',
        borderColor: 'var(--badge-danger-border)',
      }}
    >
      <div
        className="p-3 rounded-2xl border"
        style={{
          backgroundColor: 'var(--bg-card)',
          borderColor: 'var(--badge-danger-border)',
          color: 'var(--badge-danger-text)',
        }}
      >
        <AlertCircle className="w-7 h-7" />
      </div>
      <div>
        <h4 className="font-bold text-sm text-[var(--text-primary)]">{title}</h4>
        <p className="text-xs mt-1 max-w-md" style={{ color: 'var(--badge-danger-text)' }}>
          {message || 'An error occurred while connecting to the backend API server.'}
        </p>
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          className="mt-2 px-4 py-2 rounded-xl btn-secondary text-xs font-semibold flex items-center gap-2"
        >
          <RefreshCw className="w-3.5 h-3.5 text-[var(--accent-primary)]" />
          Retry Request
        </button>
      )}
    </div>
  );
};
