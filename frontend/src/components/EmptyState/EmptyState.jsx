import React from 'react';
import { Database } from 'lucide-react';

export const EmptyState = ({ title = 'No records found', message, icon: Icon = Database }) => {
  return (
    <div className="glass-panel p-8 rounded-2xl text-center flex flex-col items-center justify-center space-y-3">
      <div className="p-4 rounded-2xl surface-secondary text-[var(--text-secondary)]">
        <Icon className="w-8 h-8" />
      </div>
      <div>
        <h4 className="font-bold text-sm text-[var(--text-primary)]">{title}</h4>
        <p className="text-xs text-[var(--text-secondary)] mt-1 max-w-sm">
          {message || 'No data is currently available in this section.'}
        </p>
      </div>
    </div>
  );
};
