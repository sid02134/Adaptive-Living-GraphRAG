import React from 'react';

export const TrustGauge = ({ score = 0, confidenceLevel = '', size = 'md' }) => {
  const percentage = Math.min(100, Math.max(0, score));
  const radius = size === 'lg' ? 70 : 50;
  const strokeWidth = size === 'lg' ? 12 : 8;
  const normalizedRadius = radius - strokeWidth / 2;
  const circumference = normalizedRadius * 2 * Math.PI;
  const strokeDashoffset = circumference - (percentage / 100) * circumference;

  const getColor = (val) => {
    if (val >= 85) return { stroke: '#059669', text: 'text-emerald-600' };
    if (val >= 70) return { stroke: '#2563EB', text: 'text-blue-600' };
    if (val >= 50) return { stroke: '#D97706', text: 'text-amber-600' };
    return { stroke: '#DC2626', text: 'text-red-600' };
  };

  const theme = getColor(percentage);
  const svgSize = radius * 2;

  return (
    <div className="flex flex-col items-center justify-center p-2">
      <div className="relative flex items-center justify-center">
        <svg height={svgSize} width={svgSize} className="transform -rotate-90">
          {/* Background circle */}
          <circle
            stroke="var(--border-color)"
            fill="transparent"
            strokeWidth={strokeWidth}
            r={normalizedRadius}
            cx={radius}
            cy={radius}
          />
          {/* Progress circle */}
          <circle
            stroke={theme.stroke}
            fill="transparent"
            strokeWidth={strokeWidth}
            strokeDasharray={circumference + ' ' + circumference}
            style={{ strokeDashoffset }}
            strokeLinecap="round"
            className="transition-all duration-1000 ease-out"
            r={normalizedRadius}
            cx={radius}
            cy={radius}
          />
        </svg>

        <div className="absolute flex flex-col items-center justify-center text-center">
          <span className={`font-mono font-extrabold ${size === 'lg' ? 'text-4xl' : 'text-2xl'} ${theme.text}`}>
            {percentage.toFixed(1)}%
          </span>
          <span className="text-[10px] uppercase font-semibold tracking-wider text-[var(--text-secondary)] mt-0.5">
            Trust Score
          </span>
        </div>
      </div>

      {confidenceLevel && (
        <span className="mt-3 px-3 py-1 rounded-full text-xs font-semibold bg-[var(--accent-soft)] border border-[var(--accent-border)] text-[var(--accent-primary)]">
          {confidenceLevel}
        </span>
      )}
    </div>
  );
};
