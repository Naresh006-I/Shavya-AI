import React, { useEffect, useState } from 'react';
import { CheckCircle, Edit3, RefreshCw, Database } from 'lucide-react';
import { apiFetch } from '../utils/api';

export default function ExpertWorkspace() {
  const [queueData, setQueueData] = useState({ pending_queue: [], recently_reviewed: [], recovery_reviews: [] });
  const [retrainData, setRetrainData] = useState({ samples: [], total_approved: 0, expert_agreement_rate_pct: 100 });
  const [selected, setSelected] = useState(null);
  const [expertLabel, setExpertLabel] = useState('');
  const [expertNotes, setExpertNotes] = useState('');
  const [loading, setLoading] = useState(false);

  async function loadQueue() {
    const [q, r] = await Promise.all([
      apiFetch('/api/expert/queue'),
      apiFetch('/api/expert/retraining-dataset'),
    ]);
    setQueueData(q);
    setRetrainData(r);
    if (q.pending_queue?.length > 0) {
      const first = q.pending_queue[0];
      setSelected(first);
      setExpertLabel(first.predicted_label);
    } else {
      setSelected(null);
    }
  }

  useEffect(() => {
    loadQueue().catch(() => null);
  }, []);

  async function submitReview(action) {
    if (!selected) return;
    setLoading(true);
    try {
      await apiFetch(`/api/expert/review/${selected.id}`, {
        method: 'POST',
        body: JSON.stringify({
          action,
          expert_label: expertLabel || selected.predicted_label,
          expert_notes: expertNotes,
          approve_for_retraining: true,
        }),
      });
      setExpertNotes('');
      await loadQueue();
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Pending Queue */}
        <div className="rounded-2xl border border-stone-200 bg-white p-4 shadow-sm lg:col-span-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-stone-900">
              Expert Validation Queue ({queueData.pending_queue.length})
            </h2>
            <button type="button" onClick={loadQueue} className="text-xs text-emerald-700 hover:underline flex items-center gap-1">
              <RefreshCw className="h-3.5 w-3.5" /> Refresh
            </button>
          </div>
          {queueData.pending_queue.length === 0 ? (
            <p className="rounded-xl bg-emerald-50 p-4 text-xs text-emerald-800">
              All low-confidence and rare cases have been reviewed!
            </p>
          ) : (
            <div className="space-y-2">
              {queueData.pending_queue.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    setSelected(item);
                    setExpertLabel(item.predicted_label);
                  }}
                  className={`w-full rounded-xl border p-3 text-left text-xs transition ${
                    selected?.id === item.id ? 'border-emerald-600 bg-emerald-50/40' : 'border-stone-200 hover:bg-stone-50'
                  }`}
                >
                  <div className="flex justify-between font-bold text-stone-900">
                    <span>{item.crop}: {item.predicted_label}</span>
                    <span className="text-amber-700">{Math.round(item.confidence * 100)}% conf</span>
                  </div>
                  <p className="mt-1 text-stone-500">
                    Farmer: {item.farmer_name} · {item.district} · Severity {item.severity_pct}%
                  </p>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Review Action Panel */}
        <div className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm lg:col-span-7">
          {selected ? (
            <div className="space-y-4">
              <div className="flex justify-between items-start">
                <div>
                  <span className="text-xs font-semibold uppercase text-amber-700">Low Confidence / Rare Candidate</span>
                  <h3 className="text-lg font-bold text-stone-900">
                    Case #{selected.id} · {selected.crop} ({selected.crop_stage})
                  </h3>
                </div>
                <span className="rounded-full bg-stone-100 px-3 py-1 text-xs font-semibold">
                  Severity: {selected.severity_pct}%
                </span>
              </div>

              {(selected.image_path || selected.heatmap_path) && (
                <div className="grid grid-cols-2 gap-3">
                  {selected.image_path && <img src={selected.image_path} alt="Case" className="h-44 w-full rounded-xl object-cover" />}
                  {selected.heatmap_path && <img src={selected.heatmap_path} alt="Heatmap" className="h-44 w-full rounded-xl object-cover" />}
                </div>
              )}

              {selected.rare_matches?.length > 0 && (
                <div className="rounded-xl bg-indigo-50 p-3 text-xs text-indigo-950">
                  <p className="font-bold mb-1">SCOLD Rare-Disease Candidate Matches:</p>
                  <div className="flex flex-wrap gap-2">
                    {selected.rare_matches.map((m) => (
                      <button
                        key={m.label}
                        type="button"
                        onClick={() => setExpertLabel(m.label)}
                        className="rounded-lg bg-white px-2.5 py-1 font-medium ring-1 ring-indigo-200 hover:bg-indigo-100"
                      >
                        {m.label} ({Math.round(m.score * 100)}%)
                      </button>
                    ))}
                  </div>
                </div>
              )}

              <div className="space-y-3">
                <div>
                  <label className="mb-1 block text-xs font-medium text-stone-600">Confirmed / Corrected Label</label>
                  <input
                    value={expertLabel}
                    onChange={(e) => setExpertLabel(e.target.value)}
                    className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-stone-600">Extension Officer Notes</label>
                  <textarea
                    rows={2}
                    value={expertNotes}
                    onChange={(e) => setExpertNotes(e.target.value)}
                    placeholder="Field observation, microscopic confirmation, or referral instructions..."
                    className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                  />
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    disabled={loading}
                    onClick={() => submitReview('confirm')}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-700 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-800"
                  >
                    <CheckCircle className="h-4 w-4" /> Confirm & Send Advisory
                  </button>
                  <button
                    type="button"
                    disabled={loading}
                    onClick={() => submitReview('correct')}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-700 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-800"
                  >
                    <Edit3 className="h-4 w-4" /> Correct Label & Retrain
                  </button>
                  <button
                    type="button"
                    disabled={loading}
                    onClick={() => submitReview('refer')}
                    className="rounded-xl border border-stone-300 px-4 py-2 text-xs font-semibold text-stone-700 hover:bg-stone-100"
                  >
                    Refer to Lab
                  </button>
                </div>
              </div>
            </div>
          ) : (
            <div className="py-12 text-center text-sm text-stone-500">Select a pending case to inspect and confirm.</div>
          )}
        </div>
      </div>

      {/* Active Learning Dataset */}
      <div className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="flex items-center gap-2 text-sm font-bold text-stone-900">
            <Database className="h-4 w-4 text-indigo-700" />
            <span>Active Learning Retraining Pool ({retrainData.total_approved} Confirmed Samples)</span>
          </h3>
          <span className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-800">
            Model–Expert Agreement Rate: {retrainData.expert_agreement_rate_pct}%
          </span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-stone-200 text-stone-500">
                <th className="py-2">ID</th>
                <th>Crop</th>
                <th>AI Prediction</th>
                <th>Expert Label</th>
                <th>Status</th>
                <th>Source</th>
              </tr>
            </thead>
            <tbody>
              {retrainData.samples.slice(0, 8).map((s) => (
                <tr key={s.id} className="border-b border-stone-100">
                  <td className="py-2">#{s.id}</td>
                  <td>{s.crop}</td>
                  <td>{s.predicted_label}</td>
                  <td className="font-semibold text-stone-900">{s.expert_label || s.predicted_label}</td>
                  <td>{s.status}</td>
                  <td>{s.model_source}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
