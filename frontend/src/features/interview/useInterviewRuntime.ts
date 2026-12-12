import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "@shared/services/apiClient";
import {
  isAudioRecordingSupported,
  isSpeechRecognitionSupported,
  startAudioRecording,
  startSpeechRecognition,
  type AudioRecordingHandle,
} from "@shared/services/audioEngine";
import { getSpeechStatus, transcribeAudio, type TranscriptionLang } from "@shared/services/transcription.service";
import type { InterviewSession, ProgrammingLanguage } from "@shared/types";
import { interviewService } from "./interview.service";

/**
 * BR1 countdown driven by the server-fixed deadline. The client clock is corrected by the
 * server/client offset so a wrong local clock or a page reload never extends the session.
 * Without a backend session (offline studio) it falls back to a local deadline from mount.
 */
export function useDeadlineCountdown(session: InterviewSession | null, fallbackSec: number): number {
  const clockRef = useRef<{ deadlineMs: number; offsetMs: number } | null>(null);
  if (clockRef.current === null) {
    const deadline = session?.deadlineAt ? Date.parse(session.deadlineAt) : NaN;
    const server = session?.serverTime ? Date.parse(session.serverTime) : NaN;
    clockRef.current = Number.isFinite(deadline)
      ? { deadlineMs: deadline, offsetMs: Number.isFinite(server) ? server - Date.now() : 0 }
      : { deadlineMs: Date.now() + fallbackSec * 1000, offsetMs: 0 };
  }

  const compute = useCallback(() => {
    const c = clockRef.current!;
    return Math.max(0, Math.ceil((c.deadlineMs - (Date.now() + c.offsetMs)) / 1000));
  }, []);

  const [remaining, setRemaining] = useState<number>(compute);

  useEffect(() => {
    const id = window.setInterval(() => {
      const next = compute();
      setRemaining(next);
      if (next <= 0) window.clearInterval(id);
    }, 500);
    return () => window.clearInterval(id);
  }, [compute]);

  return remaining;
}

/** Debounced server-side code snapshot so a hard stop grades the latest editor content. */
export function useCodeSync(
  sessionId: string | undefined,
  code: string,
  language: ProgrammingLanguage,
  enabled: boolean,
): { flush: () => Promise<void>; lastSyncedAt: string | null; syncError: string | null } {
  const [lastSyncedAt, setLastSyncedAt] = useState<string | null>(null);
  const [syncError, setSyncError] = useState<string | null>(null);
  const latest = useRef({ code, language });
  latest.current = { code, language };
  const sentRef = useRef<string>("");

  const flush = useCallback(async () => {
    if (!sessionId) return;
    const { code: c, language: l } = latest.current;
    const key = `${l}\u0000${c}`;
    if (key === sentRef.current) return;
    try {
      const res = await interviewService.saveCode(sessionId, c, l);
      sentRef.current = key;
      setLastSyncedAt(res.savedAt);
      setSyncError(null);
    } catch (err) {
      // 409 = session already ended: nothing more to save.
      if (err instanceof ApiError && err.status === 409) return;
      setSyncError("Chưa đồng bộ được mã lên máy chủ — sẽ thử lại.");
    }
  }, [sessionId]);

  useEffect(() => {
    if (!sessionId || !enabled) return undefined;
    const t = window.setTimeout(() => void flush(), 1500);
    return () => window.clearTimeout(t);
  }, [code, language, sessionId, enabled, flush]);

  return { flush, lastSyncedAt, syncError };
}

/**
 * Push-to-talk dictation for interview turns.
 *
 * - When the backend transcribes audio (Gemini), the mic is recorded while `enabled` is true and the
 *   clip is uploaded when it turns false; the transcript is appended to the current text.
 * - Otherwise the browser's Web Speech API writes live text into the box (Chrome/Edge).
 */
export function useDictation(
  enabled: boolean,
  onText: (text: string) => void,
  options: { lang?: TranscriptionLang; currentText?: string } = {},
) {
  const textRef = useRef(options.currentText ?? "");
  textRef.current = options.currentText ?? "";
  const lang = options.lang ?? "vi-VN";
  const [epoch, setEpoch] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [transcribing, setTranscribing] = useState(false);
  const [serverMode, setServerMode] = useState<boolean | null>(null);
  const cbRef = useRef(onText);
  cbRef.current = onText;
  const usedRef = useRef<boolean>(false);
  const epochRef = useRef(epoch);
  epochRef.current = epoch;
  const mountedRef = useRef(true);
  const pendingRef = useRef(0);

  useEffect(() => {
    mountedRef.current = true;
    let cancelled = false;
    getSpeechStatus()
      .then((s) => {
        if (!cancelled) setServerMode(s.serverTranscription && isAudioRecordingSupported());
      })
      .catch(() => {
        if (!cancelled) setServerMode(false);
      });
    return () => {
      cancelled = true;
      mountedRef.current = false;
    };
  }, []);

  const browserSupported = isSpeechRecognitionSupported();
  const supported = serverMode === true || (serverMode === false && browserSupported);

  useEffect(() => {
    if (!enabled || serverMode === null) return undefined;

    if (serverMode) {
      let active = true;
      let handle: AudioRecordingHandle | null = null;
      const startedEpoch = epochRef.current;
      setError(null);
      startAudioRecording()
        .then((h) => {
          if (active) handle = h;
          else h.cancel();
        })
        .catch((err: unknown) => {
          if (active) setError(err instanceof Error ? err.message : "Không thể mở micro để ghi âm.");
        });
      return () => {
        active = false;
        const h = handle;
        if (!h) return;
        pendingRef.current += 1;
        setTranscribing(true);
        void (async () => {
          try {
            const blob = await h.stop();
            if (!blob || !mountedRef.current) return;
            const result = await transcribeAudio(blob, lang);
            // Drop the result if the turn was sent/reset meanwhile or the screen is gone.
            if (!mountedRef.current || epochRef.current !== startedEpoch) return;
            const spoken = result.text.trim();
            if (!spoken) {
              setError("Không nhận dạng được lời nói trong đoạn ghi âm. Hãy nói lại gần micro hơn.");
              return;
            }
            usedRef.current = true;
            const current = textRef.current.trim();
            cbRef.current(current ? `${current} ${spoken}` : spoken);
            setError(null);
          } catch (err) {
            if (mountedRef.current) {
              setError(err instanceof Error ? `Chuyển giọng nói thất bại: ${err.message}` : "Chuyển giọng nói thất bại.");
            }
          } finally {
            pendingRef.current -= 1;
            if (mountedRef.current && pendingRef.current === 0) setTranscribing(false);
          }
        })();
      };
    }

    if (!browserSupported) {
      setError("Trình duyệt không hỗ trợ nhận dạng giọng nói — hãy gõ câu trả lời (Chrome/Edge hỗ trợ).");
      return undefined;
    }
    let active = true;
    setError(null);
    const handle = startSpeechRecognition({
      lang,
      // Resuming after a pause (e.g. while the AI speaks) keeps what is already in the box.
      initialText: textRef.current,
      onText: (text) => {
        if (!active) return;
        usedRef.current = true;
        cbRef.current(text);
      },
      onError: (msg) => {
        if (active) setError(msg);
      },
    });
    return () => {
      active = false;
      handle?.stop();
    };
  }, [enabled, epoch, serverMode, browserSupported, lang]);

  const reset = useCallback(() => {
    usedRef.current = false;
    setEpoch((e) => e + 1);
  }, []);

  return { supported, error, usedRef, reset, transcribing, mode: serverMode ? ("server" as const) : ("browser" as const) };
}
