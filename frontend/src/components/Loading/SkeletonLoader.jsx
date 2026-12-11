import React from 'react';

export const SkeletonLoader = ({ count = 3 }) => {
  return (
    <div className="space-y-3 animate-pulse">
      {Array.from({ length: count }).map((_, i) => (
        <div
          key={i}
          className="glass-panel p-4 rounded-xl flex items-center justify-between"
        >
          <div className="space-y-2 flex-1">
            <div className="h-4 bg-[var(--bg-hover)] rounded w-1/3" />
            <div className="h-3 bg-[var(--bg-hover)] rounded w-2/3" />
          </div>
          <div className="w-10 h-10 bg-[var(--bg-hover)] rounded-xl" />
        </div>
      ))}
    </div>
  );
};
