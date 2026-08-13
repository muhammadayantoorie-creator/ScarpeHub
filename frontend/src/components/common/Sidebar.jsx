import React from 'react';
import { Link, useLocation } from 'react-router-dom';

const navItems = [
  {
    label: 'Dashboard', path: '/dashboard',
    icon: <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" />,
  },
  {
    label: 'Jobs', path: '/jobs',
    icon: <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />,
  },
  {
    label: 'New Job', path: '/jobs/create',
    icon: <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 4v16m8-8H4" />,
  },
  {
    label: 'Profile', path: '/profile',
    icon: <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />,
  },
];

export default function Sidebar({ isOpen, onClose }) {
  const location = useLocation();

  const isActive = (path) => {
    if (path === '/jobs') return location.pathname === '/jobs';
    return location.pathname.startsWith(path);
  };

  return (
    <>
      {/* Mobile overlay */}
      {isOpen && (
        <div className="fixed inset-0 z-30 bg-black/50 backdrop-blur-sm lg:hidden" onClick={onClose} />
      )}

      {/* Sidebar */}
      <aside className={`
        fixed top-16 left-0 z-30 h-[calc(100vh-4rem)] w-64 bg-surface-900/95 backdrop-blur-xl border-r border-surface-700/50
        transform transition-transform duration-300 ease-in-out
        ${isOpen ? 'translate-x-0' : '-translate-x-full'}
        lg:translate-x-0 lg:static lg:h-auto lg:min-h-[calc(100vh-4rem)]
      `}>
        <nav className="flex flex-col gap-1 p-4">
          {navItems.map((item) => (
            <Link
              key={item.path}
              to={item.path}
              onClick={onClose}
              className={`flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-semibold transition-all duration-200 group
                ${isActive(item.path)
                  ? 'bg-gradient-to-b from-brand-950/60 to-surface-950/80 text-brand-300 border border-brand-500/40 shadow-[inset_0_2px_5px_rgba(0,0,0,0.8),0_1px_0_rgba(255,255,255,0.1)]'
                  : 'text-slate-400 hover:bg-gradient-to-b hover:from-surface-800/80 hover:to-surface-850/80 hover:text-slate-100 border border-transparent shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]'
                }`}
            >
              <svg className={`w-5 h-5 flex-shrink-0 ${isActive(item.path) ? 'text-brand-400 drop-shadow-[0_0_6px_rgba(12,135,242,0.6)]' : 'text-slate-500 group-hover:text-slate-300'}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                {item.icon}
              </svg>
              {item.label}
            </Link>
          ))}
        </nav>

        {/* Bottom section */}
        <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-surface-700/30">
          <div className="px-3 py-2 rounded-lg bg-surface-800/50 border border-surface-700/30">
            <p className="text-[10px] font-medium text-slate-500 uppercase tracking-wider">ScrapeHub v1.0</p>
            <p className="text-[10px] text-slate-600 mt-0.5">Web Scraping Platform</p>
          </div>
        </div>
      </aside>
    </>
  );
}
