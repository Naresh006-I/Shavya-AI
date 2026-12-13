import React, { useEffect, useState } from 'react';
import { Mic, Volume2, Send, ShieldAlert, ShieldCheck, BookOpen } from 'lucide-react';
import { apiFetch } from '../utils/api';
import { isSpeechRecognitionSupported, speakText, startListening } from '../utils/speech';

const SAMPLE_PROMPTS = {
  en: [
    'How to control Leaf Blight safely?',
    'Brown Spot nutrient and spray management',
    'Tungro virus leafhopper control',
    'Pest Damage IPM and Neem NSKE dose',
  ],
  hi: [
    'झुलसा रोग (Blight) का इलाज क्या है?',
    'भूरा धब्बा (Brown Spot) की दवा बताएं',
    'टुंग्रो रोग नियंत्रण के लिए क्या करें?',
    'कीट क्षति (Pest Damage) का IPM उपाय',
  ],
  mr: [
    'करपा (Blight) रोगावर उपाय सांगा',
    'तपकिरी ठिपके (Brown Spot) व्यवस्थापन',
    'टुंग्रो विषाणू रोगासाठी तुडतुडे नियंत्रण',
    'कीड नुकसान (Pest Damage) निंबोळी अर्क फवारणी',
  ],
};

export default function VoiceAdvisory({ t, lang }) {
  const [question, setQuestion] = useState('');
  const [crop, setCrop] = useState('Rice');
  const [answer, setAnswer] = useState(null);
  const [listening, setListening] = useState(false);
  const [loading, setLoading] = useState(false);

  // Pesticide safety guard state
  const [pesticides, setPesticides] = useState([]);
  const [chemical, setChemical] = useState('Copper Oxychloride 50% WP');
  const [safetyCrop, setSafetyCrop] = useState('Rice');
  const [targetPest, setTargetPest] = useState('Blight');
  const [dose, setDose] = useState('2.0');
  const [daysToHarvest, setDaysToHarvest] = useState('10');
  const [safetyResult, setSafetyResult] = useState(null);

  useEffect(() => {
    apiFetch('/api/advisory/pesticides')
      .then((d) => setPesticides(d.pesticides || []))
      .catch(() => null);
  }, []);

  async function submitQuestion(qText = question) {
    if (!qText.trim()) return;
    setLoading(true);
    try {
      const data = await apiFetch('/api/advisory/ask', {
        method: 'POST',
        body: JSON.stringify({ question: qText, language: lang, crop }),
      });
      setAnswer(data);
    } finally {
      setLoading(false);
    }
  }

  function handleMic() {
    if (!isSpeechRecognitionSupported()) {
      alert('Speech recognition is not supported in this browser; please type your question.');
      return;
    }
    setListening(true);
    startListening(
      lang,
      (transcript) => {
        setListening(false);
        setQuestion(transcript);
        submitQuestion(transcript);
      },
      () => setListening(false)
    );
  }

  async function handleSafetyCheck(e) {
    e.preventDefault();
    const res = await apiFetch('/api/advisory/pesticide-check', {
      method: 'POST',
      body: JSON.stringify({
        chemical,
        crop: safetyCrop,
        target_pest: targetPest,
        planned_dose_per_liter: Number(dose),
        days_to_harvest: Number(daysToHarvest),
      }),
    });
    setSafetyResult(res);
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      {/* Grounded Multilingual Voice Assistant */}
      <div className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="flex items-center gap-2 text-base font-bold text-stone-900">
            <BookOpen className="h-5 w-5 text-emerald-700" />
            <span>{t.voiceTitle}</span>
          </h2>
          <select value={crop} onChange={(e) => setCrop(e.target.value)} className="rounded-lg border border-stone-300 px-2.5 py-1 text-xs">
            {['Tomato', 'Cotton', 'Rice', 'Onion', 'Wheat'].map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>

        <div className="flex flex-wrap gap-2">
          {(SAMPLE_PROMPTS[lang] || SAMPLE_PROMPTS.en).map((p) => (
            <button
              key={p}
              type="button"
              onClick={() => {
                setQuestion(p);
                submitQuestion(p);
              }}
              className="rounded-full bg-stone-100 px-3 py-1 text-xs font-medium text-stone-700 hover:bg-emerald-50 hover:text-emerald-800"
            >
              {p}
            </button>
          ))}
        </div>

        <div className="flex gap-2">
          <button
            type="button"
            onClick={handleMic}
            className={`inline-flex items-center gap-1.5 rounded-xl px-4 py-2.5 text-xs font-semibold transition ${
              listening ? 'bg-rose-600 text-white animate-pulse' : 'bg-stone-900 text-white hover:bg-stone-700'
            }`}
          >
            <Mic className="h-4 w-4" />
            <span>{listening ? 'Listening...' : t.speakBtn}</span>
          </button>
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && submitQuestion()}
            placeholder={t.askPlaceholder}
            className="flex-1 rounded-xl border border-stone-300 px-3 py-2 text-sm"
          />
          <button
            type="button"
            disabled={loading}
            onClick={() => submitQuestion()}
            className="rounded-xl bg-emerald-700 px-4 py-2.5 text-white hover:bg-emerald-800"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>

        {answer && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-4 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-emerald-800">Source: {answer.source}</span>
              <button
                type="button"
                onClick={() => speakText(answer.answer, lang)}
                className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-xs font-semibold text-emerald-700 ring-1 ring-emerald-300"
              >
                <Volume2 className="h-3.5 w-3.5" /> {t.listenBtn}
              </button>
            </div>
            <p className="text-sm text-stone-800 leading-relaxed">{answer.answer}</p>
            {answer.ipm_steps?.length > 0 && (
              <ul className="list-disc pl-5 text-xs text-stone-700 space-y-0.5">
                {answer.ipm_steps.map((s, idx) => (
                  <li key={idx}>{s}</li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>

      {/* Pesticide Safety Guard */}
      <div className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm space-y-4">
        <h2 className="flex items-center gap-2 text-base font-bold text-stone-900">
          <ShieldCheck className="h-5 w-5 text-emerald-700" />
          <span>{t.safetyTitle}</span>
        </h2>

        <form onSubmit={handleSafetyCheck} className="grid gap-3 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-stone-600">Chemical / Biopesticide</label>
            <select value={chemical} onChange={(e) => setChemical(e.target.value)} className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm">
              {(pesticides.length > 0
                ? pesticides.map((p) => p.chemical)
                : [
                    'Copper Oxychloride 50% WP',
                    'Azoxystrobin 23% SC',
                    'Emamectin Benzoate 5% SG',
                    'Tricyclazole 75% WP',
                    'Mancozeb 75% WP',
                    'Neem Oil / NSKE 5%',
                  ]
              ).map((name) => (
                <option key={name} value={name}>{name}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-stone-600">Crop</label>
            <select value={safetyCrop} onChange={(e) => setSafetyCrop(e.target.value)} className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm">
              {['Tomato', 'Cotton', 'Rice', 'Onion', 'Wheat'].map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-stone-600">Target Pest / Disease</label>
            <input
              value={targetPest}
              onChange={(e) => setTargetPest(e.target.value)}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-stone-600">Planned Dose (g/L or ml/L)</label>
            <input
              type="number"
              step="0.1"
              value={dose}
              onChange={(e) => setDose(e.target.value)}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-stone-600">Days Until Harvest (PHI check)</label>
            <input
              type="number"
              value={daysToHarvest}
              onChange={(e) => setDaysToHarvest(e.target.value)}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>

          <button
            type="submit"
            className="sm:col-span-2 rounded-xl bg-stone-900 py-2.5 text-sm font-semibold text-white hover:bg-stone-800"
          >
            {t.checkSafety}
          </button>
        </form>

        {safetyResult && (
          <div
            className={`rounded-xl border p-4 space-y-2 text-xs ${
              safetyResult.status === 'APPROVED'
                ? 'border-emerald-300 bg-emerald-50 text-emerald-950'
                : safetyResult.status === 'CAUTION'
                ? 'border-amber-300 bg-amber-50 text-amber-950'
                : 'border-rose-300 bg-rose-50 text-rose-950'
            }`}
          >
            <div className="flex items-center justify-between font-bold text-sm">
              <span className="flex items-center gap-1.5">
                {safetyResult.safe_to_apply ? <ShieldCheck className="h-4 w-4" /> : <ShieldAlert className="h-4 w-4" />}
                {safetyResult.status}
              </span>
              {safetyResult.required_phi_days !== undefined && (
                <span>PHI: {safetyResult.required_phi_days} days · Max: {safetyResult.recommended_max_dose}</span>
              )}
            </div>
            {safetyResult.warnings?.length > 0 && (
              <ul className="list-disc pl-5 space-y-1 font-medium">
                {safetyResult.warnings.map((w, i) => (
                  <li key={i}>{w}</li>
                ))}
              </ul>
            )}
            {safetyResult.safety_note && <p>Note: {safetyResult.safety_note} (Bee toxicity: {safetyResult.bee_toxicity})</p>}
            {safetyResult.approved_alternatives?.length > 0 && (
              <p className="pt-1 font-semibold">
                Safe Approved Alternatives: {safetyResult.approved_alternatives.join(', ')}
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
