const DB_NAME = 'agreecrop_offline_db';
const STORE_NAME = 'pending_diagnoses';

function openDb() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, 1);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: 'local_id' });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

export async function enqueueOfflineDiagnosis(item) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readwrite');
    tx.objectStore(STORE_NAME).put(item);
    tx.oncomplete = () => resolve(item);
    tx.onerror = () => reject(tx.error);
  });
}

export async function listOfflineQueue() {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readonly');
    const req = tx.objectStore(STORE_NAME).getAll();
    req.onsuccess = () => resolve(req.result || []);
    req.onerror = () => reject(req.error);
  });
}

export async function clearOfflineQueueIds(ids) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readwrite');
    const store = tx.objectStore(STORE_NAME);
    ids.forEach((id) => store.delete(id));
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

/**
 * Lightweight on-device Nano inference using HTML5 Canvas pixel lesion analysis.
 * Runs completely offline in the browser before syncing to the server!
 */
export async function runOnDeviceNanoInference(file) {
  const dataUrl = await new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });

  const img = await new Promise((resolve, reject) => {
    const el = new Image();
    el.onload = () => resolve(el);
    el.onerror = reject;
    el.src = dataUrl;
  });

  const canvas = document.createElement('canvas');
  canvas.width = 128;
  canvas.height = 128;
  const ctx = canvas.getContext('2d');
  ctx.drawImage(img, 0, 0, 128, 128);
  const { data } = ctx.getImageData(0, 0, 128, 128);

  let necrotic = 0;
  let chlorotic = 0;
  let healthy = 0;
  let total = 0;

  for (let i = 0; i < data.length; i += 4) {
    const r = data[i] / 255;
    const g = data[i + 1] / 255;
    const b = data[i + 2] / 255;
    const bright = (r + g + b) / 3;
    if (bright > 0.92 || bright < 0.05) continue;
    total++;
    if (g > r * 1.05 && g > b * 1.05) {
      healthy++;
    } else if (r >= g * 0.92 && bright < 0.52) {
      necrotic++;
    } else if (r > 0.35 && g > 0.3 && b < g * 0.78) {
      chlorotic++;
    }
  }

  const denom = Math.max(1, total);
  const lesionPct = Math.min(92, Math.max(2, ((necrotic + chlorotic) / denom) * 100));
  const severity_pct = Number(lesionPct.toFixed(1));
  const confidence = Number(Math.min(0.86, Math.max(0.54, 0.62 + (necrotic + chlorotic) / denom * 0.4)).toFixed(2));

  let local_prediction = 'Healthy';
  if (healthy / denom <= 0.72 || (necrotic + chlorotic) / denom >= 0.08) {
    if (necrotic > chlorotic * 1.4) local_prediction = 'Blight';
    else if (chlorotic > necrotic * 1.4) local_prediction = 'Tungro / Chlorosis';
    else if (necrotic >= chlorotic) local_prediction = 'Brown Spot';
    else local_prediction = 'Pest Damage';
  }

  return {
    image_base64: dataUrl,
    local_prediction,
    detected_crop: 'Auto-Detect on Sync',
    severity_pct,
    confidence,
    model_source: 'on-device-nano',
  };
}
