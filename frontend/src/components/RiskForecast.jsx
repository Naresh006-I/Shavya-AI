import React, { useEffect, useState } from 'react';
import { CloudRain, Bug, TrendingUp } from 'lucide-react';
import { apiFetch } from '../utils/api';

export default function RiskForecast({ user, effectiveOnline }) {
  const [form, setForm] = useState({
    sensor_name: 'Trap-Niphad-04',
    crop: 'Tomato',
    crop_stage: 'flowering',
    trap_count: 18,
    temp_c: 25.5,
    humidity_pct: 84,
    rainfall_mm: 12,
    soil_moisture_pct: 68,
    district: 'Nashik',
  });
  const [forecast, setForecast] = useState(null);
  const [readings, setReadings] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadData();
  }, [user, effectiveOnline]);

  async function loadData() {
    try {
      if (user && effectiveOnline) {
        const res = await apiFetch('/api/forecast/sensors');
        setReadings(res.readings || []);
        if (res.latest_forecast) setForecast(res.latest_forecast);
      } else {
        const sim = await apiFetch('/api/forecast/simulate', {
          method: 'POST',
          body: JSON.stringify(form),
        });
        setForecast(sim);
      }
    } catch {
      // ignore
    }
  }

  async function handleRun(e) {
    e.preventDefault();
    setLoading(true);
    try {
      if (user && effectiveOnline) {
        const res = await apiFetch('/api/forecast/sensor', {
          method: 'POST',
          body: JSON.stringify(form),
        });
        setForecast(res.forecast);
        await loadData();
      } else {
        const sim = await apiFetch('/api/forecast/simulate', {
          method: 'POST',
          body: JSON.stringify(form),
        });
        setForecast(sim);
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-12">
      <form onSubmit={handleRun} className="space-y-4 rounded-2xl border border-stone-200 bg-white p-5 shadow-sm lg:col-span-5">
        <div className="flex items-center gap-2">
          <Bug className="h-5 w-5 text-emerald-700" />
          <h2 className="text-base font-bold text-stone-900">Trap, Sensor & Weather Input (LightGBM)</h2>
        </div>

        <div className="grid grid-cols-2 gap-3 text-xs">
          <div>
            <label className="mb-1 block font-medium text-stone-600">Trap / Sensor ID</label>
            <input
              value={form.sensor_name}
              onChange={(e) => setForm({ ...form, sensor_name: e.target.value })}
              className="w-full rounded-lg border border-stone-300 px-2.5 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block font-medium text-stone-600">Crop</label>
            <select
              value={form.crop}
              onChange={(e) => setForm({ ...form, crop: e.target.value })}
              className="w-full rounded-lg border border-stone-300 px-2.5 py-2 text-sm"
            >
              {['Tomato', 'Cotton', 'Rice', 'Onion', 'Wheat'].map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block font-medium text-stone-600">Crop Stage</label>
            <select
              value={form.crop_stage}
              onChange={(e) => setForm({ ...form, crop_stage: e.target.value })}
              className="w-full rounded-lg border border-stone-300 px-2.5 py-2 text-sm"
            >
              {['seedling', 'vegetative', 'flowering', 'fruiting', 'bolls', 'tillering'].map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block font-medium text-stone-600">Pest Trap Count</label>
            <input
              type="number"
              value={form.trap_count}
              onChange={(e) => setForm({ ...form, trap_count: Number(e.target.value) })}
              className="w-full rounded-lg border border-stone-300 px-2.5 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block font-medium text-stone-600">Temperature (°C)</label>
            <input
              type="number"
              step="0.5"
              value={form.temp_c}
              onChange={(e) => setForm({ ...form, temp_c: Number(e.target.value) })}
              className="w-full rounded-lg border border-stone-300 px-2.5 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block font-medium text-stone-600">Humidity (%)</label>
            <input
              type="number"
              value={form.humidity_pct}
              onChange={(e) => setForm({ ...form, humidity_pct: Number(e.target.value) })}
              className="w-full rounded-lg border border-stone-300 px-2.5 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block font-medium text-stone-600">Rainfall (mm)</label>
            <input
              type="number"
              step="0.5"
              value={form.rainfall_mm}
              onChange={(e) => setForm({ ...form, rainfall_mm: Number(e.target.value) })}
              className="w-full rounded-lg border border-stone-300 px-2.5 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block font-medium text-stone-600">Soil Moisture (%)</label>
            <input
              type="number"
              value={form.soil_moisture_pct}
              onChange={(e) => setForm({ ...form, soil_moisture_pct: Number(e.target.value) })}
              className="w-full rounded-lg border border-stone-300 px-2.5 py-2 text-sm"
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="w-full rounded-xl bg-emerald-700 py-2.5 text-sm font-semibold text-white hover:bg-emerald-800"
        >
          {loading ? 'Running LightGBM...' : 'Compute 7-Day Pest Risk Forecast'}
        </button>
      </form>

      <div className="space-y-5 lg:col-span-7">
        {forecast && (
          <div className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <span className="text-xs font-semibold uppercase text-stone-400">{forecast.model_name}</span>
                <h3 className="text-lg font-bold text-stone-900">
                  Outbreak Risk: {Math.round(forecast.risk_score * 100)}% ({forecast.risk_level})
                </h3>
              </div>
              <CloudRain className="h-7 w-7 text-indigo-600" />
            </div>

            <div className="space-y-1">
              <p className="text-xs font-semibold text-stone-600">Key Risk Drivers:</p>
              <ul className="list-disc pl-5 text-xs text-stone-700 space-y-0.5">
                {forecast.drivers.map((d, i) => (
                  <li key={i}>{d}</li>
                ))}
              </ul>
            </div>

            <div>
              <h4 className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase text-stone-500">
                <TrendingUp className="h-4 w-4" /> 7-Day Projected Risk Trajectory
              </h4>
              <div className="grid grid-cols-7 gap-2 items-end h-36 rounded-xl bg-stone-50 p-3">
                {forecast.forecast_7d.map((day) => {
                  const pct = Math.round(day.risk_score * 100);
                  return (
                    <div key={day.date} className="flex flex-col items-center justify-end h-full gap-1">
                      <span className="text-[10px] font-bold text-stone-700">{pct}%</span>
                      <div
                        className={`w-full rounded-t-md transition-all ${
                          pct >= 70 ? 'bg-rose-500' : pct >= 45 ? 'bg-amber-500' : 'bg-emerald-500'
                        }`}
                        style={{ height: `${Math.max(12, pct)}%` }}
                      />
                      <span className="text-[10px] text-stone-500">{day.date.slice(5)}</span>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        )}

        {readings.length > 0 && (
          <div className="rounded-2xl border border-stone-200 bg-white p-4 shadow-sm">
            <h4 className="mb-2 text-sm font-bold text-stone-900">Recent Trap & Sensor Logs</h4>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-stone-200 text-stone-500">
                    <th className="py-2">Sensor</th>
                    <th>Crop</th>
                    <th>Trap</th>
                    <th>Temp / RH</th>
                    <th>Risk</th>
                  </tr>
                </thead>
                <tbody>
                  {readings.slice(0, 6).map((r) => (
                    <tr key={r.id} className="border-b border-stone-100">
                      <td className="py-2 font-medium text-stone-800">{r.sensor_name}</td>
                      <td>{r.crop} ({r.crop_stage})</td>
                      <td>{r.trap_count}</td>
                      <td>{r.temp_c}°C / {r.humidity_pct}%</td>
                      <td>
                        <span className="rounded-full bg-stone-100 px-2 py-0.5 font-semibold">
                          {Math.round(r.predicted_risk * 100)}% {r.risk_level}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
