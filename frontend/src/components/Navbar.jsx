import React from 'react';
import { Sprout, Wifi, WifiOff, RefreshCw, LogOut, UserCheck } from 'lucide-react';

export default function Navbar({
  t,
  lang,
  setLang,
  user,
  isOnline,
  simulateOffline,
  setSimulateOffline,
  pendingCount,
  onSyncQueue,
  onOpenAuth,
  onLogout,
  activeTab,
  setActiveTab,
}) {
  const effectiveOnline = isOnline && !simulateOffline;

  const visibleTabs = [
    { id: 'diagnose', label: t.tabs.diagnose },
    { id: 'voice', label: t.tabs.voice },
    { id: 'forecast', label: t.tabs.forecast },
    ...(user && (user.role === 'expert' || user.role === 'official')
      ? [{ id: 'expert', label: t.tabs.expert }]
      : []),
    ...(user && (user.role === 'official' || user.role === 'expert')
      ? [{ id: 'official', label: t.tabs.official }]
      : []),
  ];

  return (
    <header className="sticky top-0 z-30 border-b border-stone-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-700 text-white shadow-sm">
            <Sprout className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-stone-900">{t.appName}</h1>
            <p className="text-xs text-stone-500">{t.tagline}</p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setSimulateOffline(!simulateOffline)}
            title="Toggle simulated offline field mode"
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-medium transition ${
              effectiveOnline
                ? 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200'
                : 'bg-amber-50 text-amber-800 ring-1 ring-amber-300'
            }`}
          >
            {effectiveOnline ? <Wifi className="h-3.5 w-3.5" /> : <WifiOff className="h-3.5 w-3.5" />}
            <span>{effectiveOnline ? t.online : t.offlineMode}</span>
          </button>

          {pendingCount > 0 && (
            <button
              type="button"
              onClick={onSyncQueue}
              disabled={!effectiveOnline}
              className="inline-flex items-center gap-1.5 rounded-full bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              <span>
                {pendingCount} {t.pendingSync} · {t.syncNow}
              </span>
            </button>
          )}

          <div className="flex rounded-lg border border-stone-200 bg-stone-50 p-0.5 text-xs font-medium">
            {[
              { code: 'en', label: 'EN' },
              { code: 'hi', label: 'हिंदी' },
              { code: 'mr', label: 'मराठी' },
            ].map((item) => (
              <button
                key={item.code}
                type="button"
                onClick={() => setLang(item.code)}
                className={`rounded-md px-2.5 py-1 transition ${
                  lang === item.code ? 'bg-white text-emerald-700 shadow-sm' : 'text-stone-600 hover:text-stone-900'
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>

          {user ? (
            <div className="flex items-center gap-2 rounded-lg border border-stone-200 bg-stone-50 px-2.5 py-1 text-xs">
              <UserCheck className="h-3.5 w-3.5 text-emerald-700" />
              <span className="font-semibold text-stone-800">{user.full_name}</span>
              <span className="rounded bg-emerald-100 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-emerald-800">
                {t.roles[user.role] || user.role}
              </span>
              <button
                type="button"
                onClick={onOpenAuth}
                className="text-stone-500 underline hover:text-stone-800"
              >
                Switch
              </button>
              <button
                type="button"
                onClick={onLogout}
                title="Logout"
                className="text-stone-400 hover:text-rose-600"
              >
                <LogOut className="h-3.5 w-3.5" />
              </button>
            </div>
          ) : (
            <button
              type="button"
              onClick={onOpenAuth}
              className="rounded-lg bg-emerald-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-800"
            >
              Sign In
            </button>
          )}
        </div>
      </div>

      <nav className="mx-auto flex max-w-7xl gap-1 overflow-x-auto px-4 pb-2">
        {visibleTabs.map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id)}
            className={`whitespace-nowrap rounded-lg px-3.5 py-2 text-sm font-medium transition ${
              activeTab === tab.id
                ? 'bg-emerald-700 text-white shadow-sm'
                : 'text-stone-600 hover:bg-stone-100 hover:text-stone-900'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </nav>
    </header>
  );
}
