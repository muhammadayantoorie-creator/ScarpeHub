import React from 'react';

const statusStyles = {
  pending:   { bg: 'bg-amber-950/40', text: 'text-amber-300', border: 'border-amber-700/50', dot: 'bg-amber-400 shadow-[0_0_8px_rgba(251,191,36,0.8)]' },
  running:   { bg: 'bg-blue-950/40',  text: 'text-blue-300',  border: 'border-blue-700/50',  dot: 'bg-blue-400 animate-pulse shadow-[0_0_8px_rgba(96,165,250,0.8)]' },
  completed: { bg: 'bg-emerald-950/40', text: 'text-emerald-300', border: 'border-emerald-700/50', dot: 'bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.8)]' },
  failed:    { bg: 'bg-red-950/40',  text: 'text-red-300',  border: 'border-red-700/50',  dot: 'bg-red-400 shadow-[0_0_8px_rgba(248,113,113,0.8)]' },
};

export default function StatusBadge({ status }) {
  const style = statusStyles[status] || statusStyles.pending;
  return (
    <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold border ${style.bg} ${style.text} ${style.border} shadow-[inset_0_2px_4px_rgba(0,0,0,0.7),0_1px_0_rgba(255,255,255,0.1)]`}>
      <span className={`w-2 h-2 rounded-full ${style.dot}`} />
      {status ? status.charAt(0).toUpperCase() + status.slice(1) : 'Pending'}
    </span>
  );
}
