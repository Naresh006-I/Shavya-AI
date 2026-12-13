const LANG_BCP47 = {
  en: 'en-IN',
  hi: 'hi-IN',
  mr: 'mr-IN',
};

export function isSpeechRecognitionSupported() {
  return Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);
}

export function startListening(language, onResult, onError) {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    onError?.('Speech recognition is not supported in this browser.');
    return null;
  }
  const recognition = new SpeechRec();
  recognition.lang = LANG_BCP47[language] || 'en-IN';
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;

  recognition.onresult = (event) => {
    const transcript = event.results?.[0]?.[0]?.transcript || '';
    onResult?.(transcript);
  };
  recognition.onerror = (event) => {
    onError?.(event.error || 'Voice capture failed');
  };
  recognition.start();
  return recognition;
}

export function speakText(text, language = 'en') {
  if (!('speechSynthesis' in window) || !text) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = LANG_BCP47[language] || 'en-IN';
  utterance.rate = 0.95;
  window.speechSynthesis.speak(utterance);
}
