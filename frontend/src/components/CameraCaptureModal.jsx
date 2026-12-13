import React, { useEffect, useRef, useState } from 'react';
import { Camera, RefreshCw, X, Check, Smartphone, Laptop, FlipHorizontal } from 'lucide-react';

export default function CameraCaptureModal({ isOpen, onClose, onCaptureFile }) {
  const videoRef = useRef(null);
  const streamRef = useRef(null);

  const [facingMode, setFacingMode] = useState('environment');
  const [devices, setDevices] = useState([]);
  const [selectedDeviceId, setSelectedDeviceId] = useState('');
  const [mirror, setMirror] = useState(false);
  const [error, setError] = useState('');
  const [starting, setStarting] = useState(false);
  const [frameReady, setFrameReady] = useState(false);

  function stopStream() {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    setFrameReady(false);
  }

  async function startCamera(opts = {}) {
    if (!navigator.mediaDevices?.getUserMedia) {
      setError('Live camera API is unavailable in this browser context. Use "Upload Any Plant / Leaf Photo" instead.');
      return;
    }
    setError('');
    setStarting(true);
    stopStream();

    const mode = opts.facingMode ?? facingMode;
    const deviceId = opts.deviceId !== undefined ? opts.deviceId : selectedDeviceId;

    const videoConstraints = deviceId
      ? { deviceId: { exact: deviceId }, width: { ideal: 1280 }, height: { ideal: 720 } }
      : { facingMode: { ideal: mode }, width: { ideal: 1280 }, height: { ideal: 720 } };

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: videoConstraints,
        audio: false,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play().catch(() => null);
      }
      const allDevices = await navigator.mediaDevices.enumerateDevices();
      const videoInputs = allDevices.filter((d) => d.kind === 'videoinput');
      setDevices(videoInputs);
      if (!deviceId && videoInputs.length > 0) {
        const activeTrack = stream.getVideoTracks()[0];
        const activeId = activeTrack?.getSettings?.().deviceId;
        if (activeId) setSelectedDeviceId(activeId);
      }
    } catch (err) {
      if (!deviceId && mode === 'environment') {
        try {
          const fallbackStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
          streamRef.current = fallbackStream;
          if (videoRef.current) {
            videoRef.current.srcObject = fallbackStream;
            await videoRef.current.play().catch(() => null);
          }
          const allDevices = await navigator.mediaDevices.enumerateDevices();
          setDevices(allDevices.filter((d) => d.kind === 'videoinput'));
          setFacingMode('user');
          setStarting(false);
          return;
        } catch (fallbackErr) {
          setError(`Camera permission denied or no camera found: ${fallbackErr.message}`);
        }
      } else {
        setError(`Could not open camera: ${err.message}`);
      }
    } finally {
      setStarting(false);
    }
  }

  useEffect(() => {
    if (isOpen) {
      startCamera({ facingMode, deviceId: '' });
    } else {
      stopStream();
    }
    return () => stopStream();
  }, [isOpen]);

  if (!isOpen) return null;

  async function handleCapture() {
    const video = videoRef.current;
    if (!video || !video.videoWidth || !video.videoHeight) {
      setError('Camera stream is still warming up. Wait a moment and try again.');
      return;
    }

    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext('2d');
    if (mirror) {
      ctx.translate(canvas.width, 0);
      ctx.scale(-1, 1);
    }
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', 0.92));
    if (!blob) {
      setError('Failed to capture image frame from camera.');
      return;
    }
    const file = new File([blob], `camera_plant_${Date.now()}.jpg`, { type: 'image/jpeg' });
    stopStream();
    onCaptureFile(file);
    onClose();
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <div className="w-full max-w-xl rounded-2xl bg-white p-5 shadow-2xl space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Camera className="h-5 w-5 text-emerald-700" />
            <h3 className="text-base font-bold text-stone-900">Capture Plant Photo (Phone / Laptop Camera)</h3>
          </div>
          <button
            type="button"
            onClick={() => {
              stopStream();
              onClose();
            }}
            className="rounded-lg p-1 text-stone-400 hover:bg-stone-100"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => {
              setSelectedDeviceId('');
              setFacingMode('environment');
              setMirror(false);
              startCamera({ facingMode: 'environment', deviceId: '' });
            }}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold ${
              facingMode === 'environment' && !selectedDeviceId
                ? 'bg-emerald-700 text-white'
                : 'bg-stone-100 text-stone-700 hover:bg-stone-200'
            }`}
          >
            <Smartphone className="h-3.5 w-3.5" /> Phone Back Camera
          </button>
          <button
            type="button"
            onClick={() => {
              setSelectedDeviceId('');
              setFacingMode('user');
              startCamera({ facingMode: 'user', deviceId: '' });
            }}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold ${
              facingMode === 'user' && !selectedDeviceId
                ? 'bg-emerald-700 text-white'
                : 'bg-stone-100 text-stone-700 hover:bg-stone-200'
            }`}
          >
            <Laptop className="h-3.5 w-3.5" /> Laptop / Front Camera
          </button>

          <button
            type="button"
            onClick={() => setMirror((m) => !m)}
            className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-medium ${
              mirror ? 'bg-indigo-100 text-indigo-800' : 'bg-stone-100 text-stone-600'
            }`}
          >
            <FlipHorizontal className="h-3.5 w-3.5" /> Mirror
          </button>

          {devices.length > 1 && (
            <select
              value={selectedDeviceId}
              onChange={(e) => {
                const id = e.target.value;
                setSelectedDeviceId(id);
                startCamera({ deviceId: id });
              }}
              className="flex-1 rounded-lg border border-stone-300 px-2.5 py-1.5 text-xs"
            >
              {devices.map((d, idx) => (
                <option key={d.deviceId} value={d.deviceId}>
                  {d.label || `Camera ${idx + 1}`}
                </option>
              ))}
            </select>
          )}
        </div>

        <div className="relative overflow-hidden rounded-xl bg-stone-900 aspect-video flex items-center justify-center">
          <video
            ref={videoRef}
            playsInline
            muted
            autoPlay
            onLoadedMetadata={() => setFrameReady(true)}
            className={`h-full w-full object-cover ${mirror ? '-scale-x-100' : ''}`}
          />
          {starting && (
            <div className="absolute inset-0 flex items-center justify-center bg-black/40 text-xs font-medium text-white">
              <RefreshCw className="mr-2 h-4 w-4 animate-spin" /> Starting camera...
            </div>
          )}
          <div className="pointer-events-none absolute inset-6 rounded-xl border-2 border-dashed border-emerald-400/70" />
        </div>

        {error && <p className="rounded-lg bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700">{error}</p>}

        <div className="flex justify-end gap-2">
          <button
            type="button"
            onClick={() => {
              stopStream();
              onClose();
            }}
            className="rounded-xl border border-stone-300 px-4 py-2 text-xs font-semibold text-stone-700 hover:bg-stone-50"
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={starting || !frameReady || !!error}
            onClick={handleCapture}
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-700 px-5 py-2 text-xs font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
          >
            <Check className="h-4 w-4" /> Capture Leaf Photo
          </button>
        </div>
      </div>
    </div>
  );
}
