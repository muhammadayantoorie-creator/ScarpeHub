import React from 'react';

export default function Card({ children, className = '', hover = false, padding = 'p-6' }) {
  return (
    <div className={`${hover ? 'glass-card-hover' : 'glass-card'} ${padding} ${className}`}>
      {children}
    </div>
  );
}

export function StatCard({ icon, label, value, change, color = 'brand' }) {
  const colorMap = {
    brand:   'from-brand-500/30 to-brand-700/20 text-brand-300 border-brand-500/40 shadow-[inset_0_1px_0_rgba(255,255,255,0.3),0_4px_10px_rgba(12,135,242,0.3)]',
    emerald: 'from-emerald-500/30 to-emerald-700/20 text-emerald-300 border-emerald-500/40 shadow-[inset_0_1px_0_rgba(255,255,255,0.3),0_4px_10px_rgba(16,185,129,0.3)]',
    amber:   'from-amber-500/30 to-amber-700/20 text-amber-300 border-amber-500/40 shadow-[inset_0_1px_0_rgba(255,255,255,0.3),0_4px_10px_rgba(245,158,11,0.3)]',
    red:     'from-red-500/30 to-red-700/20 text-red-300 border-red-500/40 shadow-[inset_0_1px_0_rgba(255,255,255,0.3),0_4px_10px_rgba(239,68,68,0.3)]',
    blue:    'from-blue-500/30 to-blue-700/20 text-blue-300 border-blue-500/40 shadow-[inset_0_1px_0_rgba(255,255,255,0.3),0_4px_10px_rgba(59,130,246,0.3)]',
  };

  return (
    <div className="glass-card p-5 animate-fade-in">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-1 drop-shadow-[0_1px_1px_rgba(0,0,0,0.8)]">{label}</p>
          <p className="text-2xl font-extrabold text-white drop-shadow-[0_2px_4px_rgba(0,0,0,0.6)]">{value}</p>
          {change !== undefined && (
            <p className={`text-xs font-medium mt-1 ${change >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
              {change >= 0 ? '↑' : '↓'} {Math.abs(change)}%
            </p>
          )}
        </div>
        <div className={`w-11 h-11 rounded-xl bg-gradient-to-br border flex items-center justify-center ${colorMap[color] || colorMap.brand}`}>
          {icon}
        </div>
      </div>
    </div>
  );
}
