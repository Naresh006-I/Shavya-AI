import React, { useState } from 'react';
import { X, ShieldCheck } from 'lucide-react';
import { apiFetch, setAuth } from '../utils/api';

const DEMO_ACCOUNTS = [
  { username: 'farmer1', password: 'farmer123', label: 'Ramesh Patil (Farmer · Nashik · Marathi)', role: 'farmer' },
  { username: 'farmer2', password: 'farmer123', label: 'Sita Devi (Farmer · Sinnar · Hindi)', role: 'farmer' },
  { username: 'expert1', password: 'expert123', label: 'Dr. Ananya Deshmukh (KVK Expert)', role: 'expert' },
  { username: 'official1', password: 'official123', label: 'Vikram Kulkarni (Agri Official)', role: 'official' },
];

export default function AuthModal({ isOpen, onClose, onLoginSuccess }) {
  const [username, setUsername] = useState('farmer1');
  const [password, setPassword] = useState('farmer123');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  if (!isOpen) return null;

  async function doLogin(u, p) {
    setError('');
    setLoading(true);
    try {
      const data = await apiFetch('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ username: u, password: p }),
      });
      setAuth(data.token, data.user);
      onLoginSuccess(data.user);
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-emerald-700" />
            <h2 className="text-lg font-bold text-stone-900">Shavya AI Role Sign In</h2>
          </div>
          <button type="button" onClick={onClose} className="rounded-lg p-1 text-stone-400 hover:bg-stone-100">
            <X className="h-5 w-5" />
          </button>
        </div>

        <p className="mb-3 text-xs text-stone-500">Quick-switch demo profiles to test Farmer, KVK Expert, and Official workflows:</p>

        <div className="mb-4 grid gap-2">
          {DEMO_ACCOUNTS.map((acc) => (
            <button
              key={acc.username}
              type="button"
              disabled={loading}
              onClick={() => doLogin(acc.username, acc.password)}
              className="flex items-center justify-between rounded-xl border border-stone-200 px-3 py-2.5 text-left text-xs font-medium hover:border-emerald-500 hover:bg-emerald-50/50"
            >
              <span className="text-stone-800">{acc.label}</span>
              <span className="rounded bg-stone-100 px-2 py-0.5 text-[10px] font-semibold uppercase text-stone-600">
                {acc.role}
              </span>
            </button>
          ))}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            doLogin(username, password);
          }}
          className="space-y-3 border-t border-stone-200 pt-4"
        >
          <div>
            <label className="mb-1 block text-xs font-medium text-stone-600">Username</label>
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-stone-600">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          {error && <p className="text-xs font-medium text-rose-600">{error}</p>}
          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-emerald-700 py-2.5 text-sm font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
          >
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>
      </div>
    </div>
  );
}
