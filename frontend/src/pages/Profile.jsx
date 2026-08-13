import React from 'react';
import { useAuth } from '../context/AuthContext';
import Card from '../components/common/Card';
import Button from '../components/common/Button';

export default function Profile() {
  const { user, logout } = useAuth();

  return (
    <div className="max-w-2xl mx-auto space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-white">User Profile</h1>
        <p className="text-sm text-slate-400 mt-1">Manage your account information and preferences.</p>
      </div>

      <Card>
        <div className="flex items-center gap-4 border-b border-surface-700/50 pb-6 mb-6">
          <div className="w-16 h-16 rounded-full bg-gradient-to-br from-brand-500 to-purple-500 flex items-center justify-center text-white text-2xl font-bold">
            {user?.name?.charAt(0)?.toUpperCase() || 'U'}
          </div>
          <div>
            <h2 className="text-lg font-bold text-white">{user?.name}</h2>
            <p className="text-sm text-slate-400">{user?.email}</p>
          </div>
        </div>

        <div className="space-y-4 text-sm">
          <div>
            <label className="text-xs text-slate-500 uppercase tracking-wider font-semibold">User ID</label>
            <p className="text-slate-200 mt-1 font-mono">{user?.id}</p>
          </div>
          <div>
            <label className="text-xs text-slate-500 uppercase tracking-wider font-semibold">Account Created</label>
            <p className="text-slate-200 mt-1">
              {user?.created_at ? new Date(user.created_at).toLocaleDateString() : '-'}
            </p>
          </div>
        </div>

        <div className="pt-6 mt-6 border-t border-surface-700/50 flex justify-end">
          <Button variant="danger" onClick={logout}>
            Sign Out
          </Button>
        </div>
      </Card>
    </div>
  );
}
