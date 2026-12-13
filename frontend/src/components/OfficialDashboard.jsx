import React, { useEffect, useState } from 'react';
import { BarChart3, Megaphone } from 'lucide-react';
import { apiFetch } from '../utils/api';

export default function OfficialDashboard() {
  const [stats, setStats] = useState(null);
  const [disease, setDisease] = useState('Tomato Late Blight');
  const [district, setDistrict] = useState('Nashik');
  const [messageEn, setMessageEn] = useState(
    'District Agri Dept Alert: Inspect tomato plots for Late Blight within 48 hours and follow Copper Oxychloride advisory.'
  );
  const [sentNotice, setSentNotice] = useState('');

  async function loadStats() {
    const res = await apiFetch('/api/hotspots/official-stats');
    setStats(res);
  }

  useEffect(() => {
    loadStats().catch(() => null);
  }, []);

  async function handleBroadcast(e) {
    e.preventDefault();
    setSentNotice('');
    await apiFetch('/api/hotspots/broadcast', {
      method: 'POST',
      body: JSON.stringify({
        disease_label: disease,
        district,
        channel: 'WhatsApp + SMS',
        message_en: messageEn,
      }),
    });
    setSentNotice(`Broadcast alert dispatched via WhatsApp & SMS to ${district} farmers!`);
    await loadStats();
  }

  const kpis = stats?.kpis;

  return (
    <div className="space-y-6">
      {kpis && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { label: 'Total Field Diagnoses', value: kpis.total_diagnoses },
            { label: 'Pending Expert Reviews', value: kpis.pending_expert_reviews },
            { label: 'Active DBSCAN Hotspots', value: kpis.active_hotspot_clusters },
            { label: 'SMS / WhatsApp Alerts Sent', value: kpis.outbreak_alerts_sent },
            { label: 'Expert Agreement Rate', value: `${kpis.expert_agreement_rate_pct}%` },
            { label: 'Retraining Pool Samples', value: kpis.retraining_approved_samples },
            { label: 'Recovery Follow-ups', value: kpis.recovery_followups },
            { label: 'Recovery Success Rate', value: `${kpis.recovery_success_rate_pct}%` },
          ].map((card) => (
            <div key={card.label} className="rounded-2xl border border-stone-200 bg-white p-4 shadow-sm">
              <p className="text-xs font-medium text-stone-500">{card.label}</p>
              <p className="mt-1 text-2xl font-bold text-stone-900">{card.value}</p>
            </div>
          ))}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm lg:col-span-6 space-y-3">
          <h3 className="flex items-center gap-2 text-sm font-bold text-stone-900">
            <BarChart3 className="h-4 w-4 text-emerald-700" />
            <span>Crop Surveillance Breakdown</span>
          </h3>
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-stone-200 text-stone-500">
                <th className="py-2">Crop</th>
                <th>Reported Cases</th>
                <th>Avg Leaf Severity</th>
              </tr>
            </thead>
            <tbody>
              {(stats?.crop_breakdown || []).map((row) => (
                <tr key={row.crop} className="border-b border-stone-100">
                  <td className="py-2 font-semibold text-stone-800">{row.crop}</td>
                  <td>{row.count}</td>
                  <td>{row.avg_severity}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <form onSubmit={handleBroadcast} className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm lg:col-span-6 space-y-3">
          <h3 className="flex items-center gap-2 text-sm font-bold text-stone-900">
            <Megaphone className="h-4 w-4 text-rose-600" />
            <span>Broadcast District Outbreak Alert (WhatsApp + SMS)</span>
          </h3>
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <label className="mb-1 block font-medium text-stone-600">Target Disease / Pest</label>
              <input value={disease} onChange={(e) => setDisease(e.target.value)} className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="mb-1 block font-medium text-stone-600">District</label>
              <input value={district} onChange={(e) => setDistrict(e.target.value)} className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm" />
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-stone-600">Advisory Message</label>
            <textarea
              rows={3}
              value={messageEn}
              onChange={(e) => setMessageEn(e.target.value)}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          {sentNotice && <p className="rounded-lg bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-800">{sentNotice}</p>}
          <button
            type="submit"
            className="w-full rounded-xl bg-rose-600 py-2.5 text-sm font-semibold text-white hover:bg-rose-700"
          >
            Dispatch Outbreak Alert
          </button>
        </form>
      </div>
    </div>
  );
}
