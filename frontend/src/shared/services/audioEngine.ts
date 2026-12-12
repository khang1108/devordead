/**
 * Real browser audio engine (Web Audio API + MediaDevices + Web Speech Synthesis).
 * Hỗ trợ kiểm tra micro/loa thực tế (UC10), thu sóng âm thật cho Waveform & 3D AI Orb (UC05, UC11, UC12).
 */

export interface LiveMicHandle {
  stream: MediaStream;
  audioCtx: AudioContext;
  analyser: AnalyserNode;
  stop: () => void;
}

export async function startMicrophoneStream(): Promise<LiveMicHandle> {
  if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
    throw new Error("Trình duyệt không hỗ trợ MediaDevices API (cần HTTPS hoặc localhost).");
  }

  const stream = await navigator.mediaDevices.getUserMedia({
    audio: {
      echoCancellation: true,
      noiseSuppression: true,
      autoGainControl: true,
    },
  });

  const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
  const audioCtx = new AudioCtx();
  if (audioCtx.state === "suspended") {
    await audioCtx.resume();
  }

  const source = audioCtx.createMediaStreamSource(stream);
  const analyser = audioCtx.createAnalyser();
  analyser.fftSize = 256;
  analyser.smoothingTimeConstant = 0.78;
  source.connect(analyser);

  const stop = () => {
    stream.getTracks().forEach((track) => track.stop());
    source.disconnect();
    void audioCtx.close().catch(() => undefined);
  };

  return { stream, audioCtx, analyser, stop };
}

export interface AudioRecordingHandle {
  /** Stops recording and resolves with the captured audio (null when nothing was recorded). */
  stop: () => Promise<Blob | null>;
  /** Stops recording and drops the audio. */
  cancel: () => void;
}

const RECORDER_MIME_TYPES = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus", "audio/mp4"];

export function isAudioRecordingSupported(): boolean {
  return typeof window !== "undefined" && typeof window.MediaRecorder !== "undefined" && !!navigator.mediaDevices?.getUserMedia;
}

/**
 * Records compressed audio (Opus, ~32 kbps) for server-side transcription.
 * Pass an existing stream to reuse it (its tracks are left running); otherwise the mic is opened and closed here.
 */
export async function startAudioRecording(existing?: MediaStream): Promise<AudioRecordingHandle> {
  if (!isAudioRecordingSupported()) {
    throw new Error("Trình duyệt không hỗ trợ ghi âm (MediaRecorder).");
  }
  const stream =
    existing ??
    (await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
    }));
  const ownsStream = !existing;
  const mimeType = RECORDER_MIME_TYPES.find((t) => MediaRecorder.isTypeSupported(t));
  const recorder = new MediaRecorder(stream, { ...(mimeType ? { mimeType } : {}), audioBitsPerSecond: 32_000 });
  const chunks: Blob[] = [];
  recorder.ondataavailable = (ev) => {
    if (ev.data.size > 0) chunks.push(ev.data);
  };
  recorder.start(1000);

  const release = () => {
    if (ownsStream) stream.getTracks().forEach((t) => t.stop());
  };

  return {
    stop: () =>
      new Promise((resolve) => {
        if (recorder.state === "inactive") {
          release();
          resolve(null);
          return;
        }
        recorder.onstop = () => {
          release();
          resolve(chunks.length ? new Blob(chunks, { type: recorder.mimeType || mimeType || "audio/webm" }) : null);
        };
        recorder.stop();
      }),
    cancel: () => {
      recorder.ondataavailable = null;
      recorder.onstop = null;
      if (recorder.state !== "inactive") recorder.stop();
      release();
    },
  };
}

export async function testMicrophonePermission(): Promise<{ ok: true; deviceLabel: string }> {
  if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
    throw new Error("Trình duyệt chưa hỗ trợ truy cập micro (MediaDevices API).");
  }
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  const track = stream.getAudioTracks()[0];
  const deviceLabel = track?.label || "Microphone mặc định";
  stream.getTracks().forEach((t) => t.stop());
  return { ok: true, deviceLabel };
}

export async function playTestTone(): Promise<void> {
  const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
  if (!AudioCtx) {
    throw new Error("Trình duyệt không hỗ trợ Web Audio API.");
  }
  const ctx = new AudioCtx();
  if (ctx.state === "suspended") {
    await ctx.resume();
  }

  const now = ctx.currentTime;
  const playNote = (freq: number, start: number, duration: number) => {
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(freq, start);
    gain.gain.setValueAtTime(0.0001, start);
    gain.gain.exponentialRampToValueAtTime(0.12, start + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.0001, start + duration);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(start);
    osc.stop(start + duration + 0.02);
  };

  playNote(523.25, now, 0.14); // C5
  playNote(659.25, now + 0.16, 0.22); // E5

  window.setTimeout(() => {
    void ctx.close().catch(() => undefined);
  }, 600);
}

export function speakText(text: string, lang: "vi-VN" | "en-US" = "vi-VN", onEnd?: () => void): () => void {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) {
    onEnd?.();
    return () => undefined;
  }

  try {
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = lang;
    utterance.rate = 1;
    utterance.onend = () => onEnd?.();
    utterance.onerror = () => onEnd?.();
    window.speechSynthesis.speak(utterance);
    return () => {
      try {
        window.speechSynthesis.cancel();
      } catch {
        // ignore
      }
    };
  } catch {
    onEnd?.();
    return () => undefined;
  }
}

/* ---------- Speech-to-text (Web Speech API, AT02) ---------- */

interface SpeechRecognitionAlternativeLike {
  transcript: string;
}
interface SpeechRecognitionResultLike {
  isFinal: boolean;
  length: number;
  [index: number]: SpeechRecognitionAlternativeLike;
}
interface SpeechRecognitionEventLike {
  resultIndex: number;
  results: { length: number; [index: number]: SpeechRecognitionResultLike };
}
interface SpeechRecognitionLike {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((ev: SpeechRecognitionEventLike) => void) | null;
  onerror: ((ev: { error: string }) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
  abort(): void;
}
type SpeechRecognitionCtor = new () => SpeechRecognitionLike;

function getRecognitionCtor(): SpeechRecognitionCtor | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as { SpeechRecognition?: SpeechRecognitionCtor; webkitSpeechRecognition?: SpeechRecognitionCtor };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

export function isSpeechRecognitionSupported(): boolean {
  return getRecognitionCtor() !== null;
}

export interface SpeechRecognitionHandle {
  stop: () => void;
}

const SPEECH_ERROR_MESSAGES: Record<string, string> = {
  "not-allowed": "Trình duyệt chặn quyền micro cho nhận dạng giọng nói.",
  "service-not-allowed": "Dịch vụ nhận dạng giọng nói bị chặn trên trình duyệt này.",
  "no-speech": "Không nghe thấy giọng nói. Hãy nói gần micro hơn.",
  network: "Nhận dạng giọng nói cần kết nối mạng (dịch vụ của trình duyệt).",
  "audio-capture": "Không tìm thấy micro.",
};

/**
 * Live transcription. `onText` receives the full transcript so far (final + interim).
 * Returns null when the browser has no Web Speech API — callers fall back to typing.
 */
export function startSpeechRecognition(opts: {
  lang?: string;
  initialText?: string;
  onText: (text: string) => void;
  onError?: (message: string) => void;
  onEnd?: () => void;
}): SpeechRecognitionHandle | null {
  const Ctor = getRecognitionCtor();
  if (!Ctor) return null;
  const rec = new Ctor();
  rec.lang = opts.lang ?? "vi-VN";
  rec.continuous = true;
  rec.interimResults = true;
  const base = opts.initialText ? `${opts.initialText.trim()} ` : "";
  let finalText = "";
  let stopped = false;

  rec.onresult = (ev) => {
    let interim = "";
    for (let i = ev.resultIndex; i < ev.results.length; i += 1) {
      const res = ev.results[i];
      if (!res) continue;
      const chunk = res[0]?.transcript ?? "";
      if (res.isFinal) finalText += chunk;
      else interim += chunk;
    }
    opts.onText(`${base}${finalText}${interim}`.replace(/\s+/g, " ").trimStart());
  };
  rec.onerror = (ev) => {
    if (ev.error === "aborted") return;
    opts.onError?.(SPEECH_ERROR_MESSAGES[ev.error] ?? `Lỗi nhận dạng giọng nói: ${ev.error}`);
  };
  rec.onend = () => {
    // Chrome stops continuous recognition after silence; restart until the caller stops.
    if (!stopped) {
      try {
        rec.start();
        return;
      } catch {
        /* fall through */
      }
    }
    opts.onEnd?.();
  };
  try {
    rec.start();
  } catch {
    return null;
  }
  return {
    stop: () => {
      stopped = true;
      try {
        rec.stop();
      } catch {
        /* ignore */
      }
    },
  };
}
