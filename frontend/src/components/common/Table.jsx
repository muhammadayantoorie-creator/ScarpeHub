import React from 'react';

export default function Table({ columns, data, onRowClick, emptyMessage = 'No data found.' }) {
  return (
    <div className="overflow-x-auto rounded-xl border border-surface-700/60 shadow-[inset_0_2px_4px_rgba(0,0,0,0.6),0_4px_12px_rgba(0,0,0,0.4)] bg-surface-950/60">
      <table className="w-full text-sm">
        <thead>
          <tr className="bg-gradient-to-b from-surface-800 to-surface-900 border-b border-surface-700/80 shadow-[inset_0_1px_0_rgba(255,255,255,0.15)]">
            {columns.map((col) => (
              <th key={col.key} className="px-4 py-3.5 text-left text-xs font-bold text-slate-300 uppercase tracking-wider drop-shadow-[0_1px_1px_rgba(0,0,0,0.8)]">
                {col.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-surface-800/80">
          {data.length === 0 ? (
            <tr>
              <td colSpan={columns.length} className="px-4 py-12 text-center text-slate-500 font-medium">{emptyMessage}</td>
            </tr>
          ) : (
            data.map((row, i) => (
              <tr
                key={row.id || i}
                onClick={() => onRowClick?.(row)}
                className={`bg-surface-900/40 hover:bg-surface-800/80 transition-all ${onRowClick ? 'cursor-pointer hover:shadow-[inset_0_1px_0_rgba(255,255,255,0.08)]' : ''}`}
              >
                {columns.map((col) => (
                  <td key={col.key} className="px-4 py-3 text-slate-300 whitespace-nowrap">
                    {col.render ? col.render(row[col.key], row) : row[col.key]}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
