import React, { useEffect, useState } from 'react';
import { TRANSLATIONS } from './i18n/translations';
import { apiFetch, getStoredUser, setAuth } from './utils/api';
import { clearOfflineQueueIds, listOfflineQueue } from './utils/offlineDb';
import Navbar from './components/Navbar';
import AuthModal from './components/AuthModal';
import FarmerDashboard from './components/FarmerDashboard';
import VoiceAdvisory from './components/VoiceAdvisory';
import RiskForecast from './components/RiskForecast';
import ExpertWorkspace from './components/ExpertWorkspace';
import OfficialDashboard from './components/OfficialDashboard';

export default function App() {
  const [lang, setLang] = useState('en');
  const [user, setUser] = useState(() => getStoredUser());
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [simulateOffline, setSimulateOffline] = useState(false);
  const [pendingCount, setPendingCount] = useState(0);
  const [activeTab, setActiveTab] = useState('diagnose');
  const [authOpen, setAuthOpen] = useState(false);
  const [syncNotice, setSyncNotice] = useState('');

  const t = TRANSLATIONS[lang] || TRANSLATIONS.en;
  const effectiveOnline = isOnline && !simulateOffline;

  async function refreshQueueCount() {
    const items = await listOfflineQueue();
    setPendingCount(items.length);
  }

  async function handleSyncQueue() {
    if (!effectiveOnline || !user) return;
    const items = await listOfflineQueue();
    if (items.length === 0) return;
    try {
      const res = await apiFetch('/api/diagnoses/sync-offline', {
        method: 'POST',
        body: JSON.stringify(items),
      });
      await clearOfflineQueueIds(items.map((i) => i.local_id));
      await refreshQueueCount();
      setSyncNotice(`Synced ${res.synced_count} offline diagnosis item(s) to server & generated Eigen-CAM heatmaps.`);
      setTimeout(() => setSyncNotice(''), 5000);
    } catch (err) {
      setSyncNotice(`Sync failed: ${err.message}`);
    }
  }

  useEffect(() => {
    refreshQueueCount();
    const onUp = () => setIsOnline(true);
    const onDown = () => setIsOnline(false);
    window.addEventListener('online', onUp);
    window.addEventListener('offline', onDown);
    return () => {
      window.removeEventListener('online', onUp);
      window.removeEventListener('offline', onDown);
    };
  }, []);

  // Validate stored token on startup, or auto-sign-in default farmer so visitors never hit stale session errors
  useEffect(() => {
    if (!effectiveOnline) return;
    if (user) {
      apiFetch('/api/auth/me')
        .then((d) => {
          if (d?.user) setUser(d.user);
        })
        .catch(() => {
          apiFetch('/api/auth/login', {
            method: 'POST',
            body: JSON.stringify({ username: 'farmer1', password: 'farmer123' }),
          })
            .then((d) => {
              setAuth(d.token, d.user);
              setUser(d.user);
            })
            .catch(() => {
              setAuth('', null);
              setUser(null);
            });
        });
    } else {
      apiFetch('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ username: 'farmer1', password: 'farmer123' }),
      })
        .then((d) => {
          setAuth(d.token, d.user);
          setUser(d.user);
        })
        .catch(() => null);
    }
  }, [effectiveOnline]);

  useEffect(() => {
    if (effectiveOnline && user && pendingCount > 0) {
      handleSyncQueue();
    }
  }, [effectiveOnline, user]);

  function handleLogout() {
    setAuth('', null);
    setUser(null);
    setActiveTab('diagnose');
  }

  return (
    <div className="min-h-screen bg-stone-50 text-stone-900">
      <Navbar
        t={t}
        lang={lang}
        setLang={setLang}
        user={user}
        isOnline={isOnline}
        simulateOffline={simulateOffline}
        setSimulateOffline={setSimulateOffline}
        pendingCount={pendingCount}
        onSyncQueue={handleSyncQueue}
        onOpenAuth={() => setAuthOpen(true)}
        onLogout={handleLogout}
        activeTab={activeTab}
        setActiveTab={setActiveTab}
      />

      <main className="mx-auto max-w-7xl px-4 py-6 space-y-4">
        {syncNotice && (
          <div className="rounded-xl border border-indigo-200 bg-indigo-50 px-4 py-2.5 text-xs font-semibold text-indigo-900">
            {syncNotice}
          </div>
        )}

        {activeTab === 'diagnose' && (
          <FarmerDashboard
            t={t}
            lang={lang}
            user={user}
            effectiveOnline={effectiveOnline}
            onQueueChanged={refreshQueueCount}
            onRequireAuth={() => setAuthOpen(true)}
          />
        )}
        {activeTab === 'voice' && <VoiceAdvisory t={t} lang={lang} />}
        {activeTab === 'forecast' && <RiskForecast user={user} effectiveOnline={effectiveOnline} />}
        {activeTab === 'expert' && <ExpertWorkspace />}
        {activeTab === 'official' && <OfficialDashboard />}
      </main>

      <AuthModal
        isOpen={authOpen}
        onClose={() => setAuthOpen(false)}
        onLoginSuccess={(u) => {
          setUser(u);
          if (u.role === 'expert') setActiveTab('expert');
          else if (u.role === 'official') setActiveTab('official');
          else setActiveTab('diagnose');
        }}
      />
    </div>
  );
}
