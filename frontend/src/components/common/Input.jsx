import React from 'react';

export default function Input({ label, error, id, className = '', ...props }) {
  return (
    <div className={`space-y-1.5 ${className}`}>
      {label && (
        <label htmlFor={id} className="block text-sm font-medium text-slate-300">
          {label}
        </label>
      )}
      <input id={id} className={`input-field ${error ? 'border-red-500/60 focus:ring-red-500/40 focus:border-red-500' : ''}`} {...props} />
      {error && <p className="text-xs text-red-400 mt-1">{error}</p>}
    </div>
  );
}
