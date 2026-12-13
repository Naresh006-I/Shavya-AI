import React, { useEffect, useState } from 'react';
import {
  Camera,
  Upload,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Activity,
  Sparkles,
  Volume2,
  RefreshCw,
  Cpu,
  Leaf,
  FlaskConical,
  Sprout,
  ShieldCheck,
  XCircle,
  ShieldAlert,
  TrendingUp,
} from 'lucide-react';
import { apiFetch } from '../utils/api';
import { enqueueOfflineDiagnosis, runOnDeviceNanoInference } from '../utils/offlineDb';
import { speakText } from '../utils/speech';
import CameraCaptureModal from './CameraCaptureModal';

const MAX_CLIENT_BYTES = 15 * 1024 * 1024;

export default function FarmerDashboard({ t, lang, user, effectiveOnline, onQueueChanged }) {
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [cameraOpen, setCameraOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [activeDiag, setActiveDiag] = useState(null);
  const [nonPlantAlert, setNonPlantAlert] = useState('');
  const [history, setHistory] = useState([]);
  const [modelInfo, setModelInfo] = useState(null);
  const [recoveryFile, setRecoveryFile] = useState(null);
  const [recoveryNotes, setRecoveryNotes] = useState('');
  const [recoveryResult, setRecoveryResult] = useState(null);
  const [offlineBanner, setOfflineBanner] = useState('');

  useEffect(() => {
    if (effectiveOnline) {
      apiFetch('/api/diagnoses/model-info')
        .then((m) => setModelInfo(m))
        .catch(() => null);
      loadHistory();
    }
  }, [effectiveOnline, user]);

  async function loadHistory() {
    try {
      const data = await apiFetch('/api/diagnoses');
      setHistory(data.diagnoses || []);
      if (!activeDiag && !nonPlantAlert && data.diagnoses?.length > 0) {
        setActiveDiag(data.diagnoses[0]);
      }
    } catch {
      // ignore if offline
    }
  }

  function applySelectedFile(f) {
    if (!f) return;
    if (f.size > MAX_CLIENT_BYTES) {
      setError('Selected file exceeds 15 MB. Please select or capture an image under 15 MB.');
      return;
    }
    setFile(f);
    setPreviewUrl(URL.createObjectURL(f));
    setOfflineBanner('');
    setNonPlantAlert('');
    setError('');
  }

  function handleFileSelect(e) {
    applySelectedFile(e.target.files?.[0]);
  }

  async function handleDiagnose(e) {
    e.preventDefault();
    setError('');
    setOfflineBanner('');
    setNonPlantAlert('');
    if (!file) {
      setError('Please capture a plant photo with your camera or upload a plant/leaf image.');
      return;
    }

    if (!effectiveOnline) {
      setLoading(true);
      try {
        const nano = await runOnDeviceNanoInference(file);
        const localItem = {
          local_id: `offline-${Date.now()}`,
          crop: null,
          crop_stage: 'vegetative',
          district: 'All Regions',
          local_prediction: nano.local_prediction,
          image_base64: nano.image_base64,
          created_at: new Date().toISOString(),
        };
        await enqueueOfflineDiagnosis(localItem);
        onQueueChanged?.();
        setActiveDiag({
          id: localItem.local_id,
          crop: 'Auto-Detect on Sync',
          crop_stage: 'field',
          predicted_label: nano.local_prediction,
          confidence: nano.confidence,
          severity_pct: nano.severity_pct,
          severity_level: nano.severity_pct < 15 ? 'Mild' : nano.severity_pct < 35 ? 'Moderate' : 'Severe',
          model_source: 'on-device-nano (Offline)',
          status: nano.confidence < 0.72 ? 'needs_expert' : 'auto_advised',
          image_path: previewUrl,
          heatmap_path: null,
          advisory: {
            en: 'Offline Nano screening completed. Saved to IndexedDB queue; full universal crop identification, risk factors, and outcome analysis will sync automatically when online.',
            hi: 'ऑफ़लाइन फ़ोन जांच पूरी हुई। ऑनलाइन होने पर पूरी फसल पहचान व उपचार सलाह सिंक हो जाएगी।',
            mr: 'ऑफलाइन फोन तपासणी पूर्ण झाली. इंटरनेट सुरू झाल्यावर संपूर्ण पीक ओळख व उपाय सिंक होतील.',
          },
        });
        setOfflineBanner('Saved in IndexedDB offline queue! Switch back to Online mode to run full AI identification.');
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
      return;
    }

    setLoading(true);
    try {
      const form = new FormData();
      form.append('image', file);

      const data = await apiFetch('/api/diagnoses', { method: 'POST', body: form });
      if (data.is_plant === false) {
        setNonPlantAlert(data.message || 'Please upload a valid plant or leaf image.');
        setActiveDiag(null);
        return;
      }
      setActiveDiag(data);
      setRecoveryResult(null);
      await loadHistory();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleRecoveryUpload(e) {
    e.preventDefault();
    if (!activeDiag || typeof activeDiag.id !== 'number' || !recoveryFile) return;
    setLoading(true);
    try {
      const form = new FormData();
      form.append('image', recoveryFile);
      form.append('notes', recoveryNotes || 'Follow-up post-treatment leaf check');
      const res = await apiFetch(`/api/diagnoses/${activeDiag.id}/recovery`, {
        method: 'POST',
        body: form,
      });
      setRecoveryResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  const displayLabel = activeDiag?.expert_label || activeDiag?.predicted_label;
  const detectedCrop = activeDiag?.detected_crop || activeDiag?.crop;
  const guidance = activeDiag?.guidance || activeDiag?.advisory?.guidance;
  const healthStatus =
    activeDiag?.health_status ||
    activeDiag?.advisory?.health_status ||
    guidance?.health_status ||
    (displayLabel?.toLowerCase().includes('healthy')
      ? 'Healthy'
      : displayLabel?.toLowerCase().includes('uncertain')
      ? 'Uncertain'
      : 'Diseased');
  const cropCategory = activeDiag?.crop_category || activeDiag?.advisory?.crop_category || guidance?.crop_category;
  const topProbs = activeDiag?.vision_details?.top_predictions || activeDiag?.advisory?.top_predictions || [];
  const advisoryText = activeDiag?.advisory?.[lang] || activeDiag?.advisory?.en || activeDiag?.advisory?.summary;

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left: Automatic Capture & Upload (No Crop or District selection needed) */}
        <form onSubmit={handleDiagnose} className="space-y-4 rounded-2xl border border-stone-200 bg-white p-5 shadow-sm lg:col-span-5">
          <div>
            <h2 className="text-base font-bold text-stone-900">{t.diagnoseTitle}</h2>
            <p className="mt-0.5 text-xs text-stone-500">
              Open to all farmers across every region — simply capture or upload any plant photo to get automatic crop identification, solution, risk factors, and outcome analysis.
            </p>
          </div>

          {modelInfo && (
            <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-3 text-xs text-emerald-950 space-y-1">
              <div className="flex items-center justify-between font-bold gap-2">
                <span className="flex items-center gap-1.5">
                  <Cpu className="h-4 w-4 shrink-0 text-emerald-700" />
                  Universal AI Vision Pipeline
                </span>
                {modelInfo.val_accuracy !== null && (
                  <span className="rounded bg-white px-2 py-0.5 text-[11px] text-emerald-800 ring-1 ring-emerald-200">
                    Field Val Acc: {(modelInfo.val_accuracy * 100).toFixed(1)}%
                  </span>
                )}
              </div>
              <p className="text-[11px] text-emerald-900">
                Supports <b>{modelInfo.supported_crops_count || 41}+ crops</b> · PlantVillage 38-Class + MobileNetV2 Transfer Learning ({modelInfo.dataset_total_images} images) + CLIP Plant Gate
              </p>
            </div>
          )}

          <div className="rounded-xl border-2 border-dashed border-stone-300 bg-stone-50 p-4 text-center space-y-3">
            <div className="flex flex-wrap justify-center gap-2">
              <button
                type="button"
                onClick={() => setCameraOpen(true)}
                className="inline-flex items-center gap-2 rounded-xl bg-stone-900 px-4 py-2.5 text-xs font-semibold text-white hover:bg-stone-800 shadow-sm"
              >
                <Camera className="h-4 w-4 text-emerald-400" />
                <span>{t.openCamera || 'Live Camera (Phone / Laptop)'}</span>
              </button>

              <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl bg-white px-4 py-2.5 text-xs font-semibold text-stone-800 ring-1 ring-stone-300 hover:bg-stone-100">
                <Upload className="h-4 w-4 text-emerald-700" />
                <span>{t.uploadLeaf}</span>
                <input type="file" accept="image/*" capture="environment" onChange={handleFileSelect} className="hidden" />
              </label>
            </div>

            {previewUrl ? (
              <img src={previewUrl} alt="Selected plant" className="mx-auto h-52 w-52 rounded-xl object-cover ring-1 ring-stone-200" />
            ) : (
              <p className="py-6 text-xs text-stone-400">
                Supports JPG, PNG, WEBP (up to 15 MB). No crop or district input required.
              </p>
            )}
          </div>

          {error && <p className="rounded-lg bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700">{error}</p>}
          {offlineBanner && <p className="rounded-lg bg-amber-50 px-3 py-2 text-xs font-medium text-amber-800">{offlineBanner}</p>}

          <button
            type="submit"
            disabled={loading}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-700 py-3 text-sm font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
          >
            {loading ? <RefreshCw className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            <span>{effectiveOnline ? t.runDiagnosis : t.runOfflineDiagnosis}</span>
          </button>
        </form>

        {/* Right: Non-Plant Guard OR Comprehensive Universal Results */}
        <div className="space-y-5 lg:col-span-7">
          {nonPlantAlert ? (
            <div className="rounded-2xl border-2 border-rose-300 bg-rose-50 p-6 text-rose-950 space-y-3 shadow-sm">
              <div className="flex items-center gap-2.5 text-lg font-bold text-rose-800">
                <XCircle className="h-6 w-6 shrink-0" />
                <span>Invalid / Non-Plant Image Detected</span>
              </div>
              <p className="text-sm leading-relaxed">{nonPlantAlert}</p>
              <p className="text-xs text-rose-800">
                Tip: Frame a close-up of the plant leaves, stem, or affected crop area in good daylight and re-upload or capture with your camera.
              </p>
            </div>
          ) : activeDiag ? (
            <div className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm space-y-4">
              {/* Top Identification Header */}
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-0.5 font-bold text-emerald-900">
                      <Leaf className="h-3.5 w-3.5" />
                      {t.cropLabel}: {detectedCrop}
                    </span>
                    {cropCategory && (
                      <span className="rounded-full bg-stone-100 px-2.5 py-0.5 font-medium text-stone-700">
                        {cropCategory}
                      </span>
                    )}
                    <span className="text-stone-400">{activeDiag.model_source}</span>
                  </div>
                  <h3 className="text-xl font-bold text-stone-900">
                    {healthStatus === 'Healthy' ? 'Healthy Plant — No Disease Detected' : displayLabel}
                  </h3>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold ${
                      healthStatus === 'Healthy'
                        ? 'bg-emerald-100 text-emerald-800'
                        : healthStatus === 'Uncertain'
                        ? 'bg-amber-100 text-amber-900'
                        : 'bg-rose-100 text-rose-800'
                    }`}
                  >
                    {healthStatus === 'Healthy' ? (
                      <CheckCircle2 className="h-3.5 w-3.5" />
                    ) : healthStatus === 'Uncertain' ? (
                      <Clock className="h-3.5 w-3.5" />
                    ) : (
                      <AlertTriangle className="h-3.5 w-3.5" />
                    )}
                    <span>Status: {healthStatus}</span>
                  </span>
                </div>
              </div>

              {/* Confidence & Severity Bars */}
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="rounded-xl bg-stone-50 p-3.5">
                  <div className="mb-1 flex justify-between text-xs font-medium text-stone-600">
                    <span>{t.confidenceScore}</span>
                    <span className="font-bold text-stone-900">{Math.round(activeDiag.confidence * 100)}%</span>
                  </div>
                  <div className="h-2.5 w-full overflow-hidden rounded-full bg-stone-200">
                    <div
                      className={`h-full rounded-full ${activeDiag.confidence < 0.72 ? 'bg-amber-500' : 'bg-emerald-600'}`}
                      style={{ width: `${Math.round(activeDiag.confidence * 100)}%` }}
                    />
                  </div>
                </div>

                <div className="rounded-xl bg-stone-50 p-3.5">
                  <div className="mb-1 flex justify-between text-xs font-medium text-stone-600">
                    <span>{t.severityScore}</span>
                    <span className="font-bold text-stone-900">{activeDiag.severity_pct}% ({activeDiag.severity_level})</span>
                  </div>
                  <div className="h-2.5 w-full overflow-hidden rounded-full bg-stone-200">
                    <div
                      className={`h-full rounded-full ${
                        activeDiag.severity_pct > 35 ? 'bg-rose-600' : activeDiag.severity_pct > 15 ? 'bg-amber-500' : 'bg-emerald-600'
                      }`}
                      style={{ width: `${Math.min(100, activeDiag.severity_pct)}%` }}
                    />
                  </div>
                </div>
              </div>

              {/* Expected Outcome & Justification Highlight */}
              {guidance?.expected_outcome && (
                <div className="rounded-xl border border-indigo-200 bg-indigo-50/70 p-4 space-y-1.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h4 className="flex items-center gap-1.5 text-xs font-bold uppercase text-indigo-900">
                      <TrendingUp className="h-4 w-4 text-indigo-700" />
                      Expected Outcome & Justification
                    </h4>
                    {guidance.risk_level && (
                      <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-bold text-indigo-800 ring-1 ring-indigo-200">
                        {guidance.risk_level}
                      </span>
                    )}
                  </div>
                  <p className="text-sm font-medium text-stone-900 leading-relaxed">{guidance.expected_outcome}</p>
                  {guidance.justification && (
                    <p className="text-xs text-indigo-900/90">{guidance.justification}</p>
                  )}
                </div>
              )}

              {/* Top Predictions */}
              {topProbs.length > 0 && (
                <div className="rounded-xl border border-stone-200 bg-stone-50 p-3 space-y-1.5">
                  <p className="text-[11px] font-bold uppercase text-stone-500">Top AI Classification Candidates</p>
                  <div className="grid gap-1.5 sm:grid-cols-5">
                    {topProbs.slice(0, 5).map((p) => (
                      <div key={p.label} className="rounded-lg bg-white p-2 ring-1 ring-stone-200 text-xs">
                        <div className="font-semibold text-stone-800 truncate" title={p.label}>{p.label}</div>
                        <div className="text-[11px] font-bold text-emerald-700">{(p.confidence * 100).toFixed(1)}%</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Original vs CAM Heatmap */}
              {(activeDiag.image_path || activeDiag.heatmap_path) && (
                <div className="grid gap-3 sm:grid-cols-2">
                  {activeDiag.image_path && (
                    <div className="rounded-xl border border-stone-200 p-2">
                      <p className="mb-1.5 text-xs font-semibold text-stone-600">Captured Plant Image</p>
                      <img src={activeDiag.image_path} alt="Plant" className="h-48 w-full rounded-lg object-cover" />
                    </div>
                  )}
                  {activeDiag.heatmap_path && (
                    <div className="rounded-xl border border-stone-200 p-2">
                      <p className="mb-1.5 flex items-center gap-1 text-xs font-semibold text-indigo-700">
                        <Sparkles className="h-3.5 w-3.5" /> Affected Region Heatmap (CAM)
                      </p>
                      <img src={activeDiag.heatmap_path} alt="CAM Heatmap" className="h-48 w-full rounded-lg object-cover" />
                    </div>
                  )}
                </div>
              )}

              {/* Low-Confidence / Uncertain Warning */}
              {(healthStatus === 'Uncertain' || activeDiag.status === 'needs_expert') && (
                <div className="rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-xs text-amber-950 space-y-1">
                  <p className="flex items-center gap-1.5 font-bold">
                    <AlertTriangle className="h-4 w-4 text-amber-700" />
                    {healthStatus === 'Uncertain'
                      ? 'Confidence too low to confirm disease reliably — sent to KVK Expert Review'
                      : 'Low Confidence (<72%) — Automatically queued for KVK Expert confirmation'}
                  </p>
                  {activeDiag.rare_matches?.length > 0 && (
                    <p>
                      Top Candidates:{' '}
                      {activeDiag.rare_matches.map((m) => `${m.label} (${Math.round(m.score * 100)}%)`).join(' · ')}
                    </p>
                  )}
                </div>
              )}

              {/* Multilingual Voice Summary */}
              {advisoryText && (
                <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-4 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold uppercase text-emerald-800">
                      Summary Advisory ({activeDiag.advisory?.source || 'ICAR IPM'})
                    </span>
                    <button
                      type="button"
                      onClick={() => speakText(advisoryText, lang)}
                      className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-xs font-semibold text-emerald-700 ring-1 ring-emerald-300 hover:bg-emerald-100"
                    >
                      <Volume2 className="h-3.5 w-3.5" /> {t.listenBtn}
                    </button>
                  </div>
                  <p className="text-sm text-stone-800 leading-relaxed">{advisoryText}</p>
                </div>
              )}

              {/* Detailed Solution, Risk Factors & Care Cards */}
              {guidance && (
                <div className="grid gap-3 sm:grid-cols-2 text-xs">
                  <div className="rounded-xl border border-amber-200 bg-amber-50/60 p-3.5 space-y-1.5 sm:col-span-2">
                    <h4 className="flex items-center gap-1.5 font-bold text-amber-950">
                      <ShieldAlert className="h-4 w-4 text-amber-700" /> Risk Factors
                    </h4>
                    <ul className="list-disc pl-4 text-stone-800 space-y-1">
                      {guidance.risk_factors?.map((s, i) => <li key={i}>{s}</li>)}
                    </ul>
                  </div>

                  <div className="rounded-xl border border-stone-200 bg-stone-50 p-3.5 space-y-1.5">
                    <h4 className="font-bold text-stone-900">Symptoms</h4>
                    <ul className="list-disc pl-4 text-stone-700 space-y-1">
                      {guidance.symptoms?.map((s, i) => <li key={i}>{s}</li>)}
                    </ul>
                  </div>

                  <div className="rounded-xl border border-stone-200 bg-stone-50 p-3.5 space-y-1.5">
                    <h4 className="font-bold text-stone-900">Possible Causes</h4>
                    <ul className="list-disc pl-4 text-stone-700 space-y-1">
                      {guidance.possible_causes?.map((s, i) => <li key={i}>{s}</li>)}
                    </ul>
                  </div>

                  <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-3.5 space-y-1.5">
                    <h4 className="flex items-center gap-1.5 font-bold text-emerald-900">
                      <ShieldCheck className="h-4 w-4" /> Recommended Solution & Treatment
                    </h4>
                    <ul className="list-disc pl-4 text-stone-800 space-y-1">
                      {guidance.recommended_treatment?.map((s, i) => <li key={i}>{s}</li>)}
                    </ul>
                  </div>

                  <div className="rounded-xl border border-lime-200 bg-lime-50/60 p-3.5 space-y-1.5">
                    <h4 className="flex items-center gap-1.5 font-bold text-lime-900">
                      <Sprout className="h-4 w-4" /> Organic Treatment Methods
                    </h4>
                    <ul className="list-disc pl-4 text-stone-800 space-y-1">
                      {guidance.organic_treatment?.map((s, i) => <li key={i}>{s}</li>)}
                    </ul>
                  </div>

                  <div className="rounded-xl border border-indigo-200 bg-indigo-50/50 p-3.5 space-y-1.5">
                    <h4 className="flex items-center gap-1.5 font-bold text-indigo-900">
                      <FlaskConical className="h-4 w-4" /> Verified Chemical Options
                    </h4>
                    <ul className="list-disc pl-4 text-stone-800 space-y-1">
                      {guidance.chemical_treatment?.map((s, i) => <li key={i}>{s}</li>)}
                    </ul>
                  </div>

                  <div className="rounded-xl border border-stone-200 bg-stone-50 p-3.5 space-y-1.5">
                    <h4 className="font-bold text-stone-900">Prevention & Fertilizer / Crop Care</h4>
                    <ul className="list-disc pl-4 text-stone-700 space-y-1">
                      {guidance.prevention_methods?.map((s, i) => <li key={`p-${i}`}>{s}</li>)}
                      {guidance.fertilizer_and_crop_care?.map((s, i) => <li key={`f-${i}`}>{s}</li>)}
                    </ul>
                  </div>
                </div>
              )}

              {/* Recovery Tracker */}
              {typeof activeDiag.id === 'number' && (
                <form onSubmit={handleRecoveryUpload} className="rounded-xl border border-stone-200 bg-stone-50 p-4 space-y-3">
                  <div className="flex items-center gap-2">
                    <Activity className="h-4 w-4 text-emerald-700" />
                    <h4 className="text-sm font-bold text-stone-900">{t.recoveryTitle}</h4>
                  </div>
                  <div className="flex flex-wrap items-center gap-3">
                    <input
                      type="file"
                      accept="image/*"
                      onChange={(e) => setRecoveryFile(e.target.files?.[0] || null)}
                      className="text-xs"
                    />
                    <input
                      value={recoveryNotes}
                      onChange={(e) => setRecoveryNotes(e.target.value)}
                      placeholder="Treatment notes (e.g., 5 days post-spray)"
                      className="flex-1 rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-xs"
                    />
                    <button
                      type="submit"
                      disabled={!recoveryFile || loading}
                      className="rounded-lg bg-stone-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-stone-700 disabled:opacity-40"
                    >
                      {t.uploadFollowup}
                    </button>
                  </div>
                  {recoveryResult && (
                    <div className="rounded-lg bg-white p-3 ring-1 ring-stone-200 text-xs flex flex-wrap items-center justify-between gap-2">
                      <span>
                        Baseline: <b>{recoveryResult.baseline_severity_pct}%</b> → Follow-up:{' '}
                        <b>{recoveryResult.followup_severity_pct}%</b>
                      </span>
                      <span
                        className={`rounded-full px-2.5 py-0.5 font-semibold ${
                          recoveryResult.improvement_pct > 0 ? 'bg-emerald-100 text-emerald-800' : 'bg-rose-100 text-rose-800'
                        }`}
                      >
                        {recoveryResult.improvement_pct > 0 ? `-${recoveryResult.improvement_pct}% Lesion Reduction` : `+${Math.abs(recoveryResult.improvement_pct)}%`} ·{' '}
                        {recoveryResult.recovery_status}
                      </span>
                    </div>
                  )}
                </form>
              )}
            </div>
          ) : (
            <div className="rounded-2xl border border-dashed border-stone-300 bg-white p-10 text-center text-sm text-stone-500">
              Capture a photo with your phone/laptop camera or upload any plant image — AI automatically identifies the crop, checks plant health, and provides solutions, risk factors, and expected outcomes.
            </div>
          )}

          {history.length > 0 && (
            <div className="rounded-2xl border border-stone-200 bg-white p-4 shadow-sm">
              <h4 className="mb-3 text-sm font-bold text-stone-900">Recent Analyses</h4>
              <div className="grid gap-2 sm:grid-cols-2">
                {history.slice(0, 6).map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => {
                      setActiveDiag(item);
                      setNonPlantAlert('');
                      setRecoveryResult(null);
                    }}
                    className={`rounded-xl border p-3 text-left transition ${
                      activeDiag?.id === item.id ? 'border-emerald-600 bg-emerald-50/40' : 'border-stone-200 hover:bg-stone-50'
                    }`}
                  >
                    <div className="flex justify-between text-xs font-semibold">
                      <span className="text-stone-900 truncate">{item.expert_label || item.predicted_label}</span>
                      <span className="text-stone-500">{item.severity_pct}%</span>
                    </div>
                    <p className="mt-1 text-[11px] text-stone-500">
                      {item.crop} · {item.status}
                    </p>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      <CameraCaptureModal
        isOpen={cameraOpen}
        onClose={() => setCameraOpen(false)}
        onCaptureFile={applySelectedFile}
      />
    </div>
  );
}
