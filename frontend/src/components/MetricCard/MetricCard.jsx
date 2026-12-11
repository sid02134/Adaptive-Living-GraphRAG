import React from 'react';

export const MetricCard = ({ title, value, unit, subtitle, icon: Icon, trend, color = 'blue' }) => {
  const colorMap = {
    blue: 'bg-blue-50 text-blue-600 border-blue-200',
    indigo: 'bg-indigo-50 text-indigo-600 border-indigo-200',
    cyan: 'bg-sky-50 text-sky-600 border-sky-200',
    purple: 'bg-purple-50 text-purple-600 border-purple-200',
    emerald: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    amber: 'bg-amber-50 text-amber-700 border-amber-200',
  };

  const iconClass = colorMap[color] || colorMap.blue;

  return (
    <div className="glass-panel-interactive rounded-2xl p-5">
      <div className="flex items-center justify-between">
        <span className="text-xs font-semibold text-[var(--text-secondary)] uppercase tracking-wider">
          {title}
        </span>
        {Icon && (
          <div className={`p-2.5 rounded-xl border ${iconClass}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>

      <div className="mt-3 flex items-baseline gap-1.5">
        <span className="text-2xl sm:text-3xl font-extrabold text-[var(--text-primary)] font-mono tracking-tight">
          {value !== undefined && value !== null ? value : '—'}
        </span>
        {unit && <span className="text-xs text-[var(--text-secondary)] font-medium">{unit}</span>}
      </div>

      {subtitle && (
        <div className="mt-2 flex items-center justify-between text-xs text-[var(--text-secondary)]">
          <span>{subtitle}</span>
          {trend && (
            <span className="text-emerald-600 font-semibold flex items-center gap-0.5">
              ↑ {trend}
            </span>
          )}
        </div>
      )}
    </div>
  );
};
