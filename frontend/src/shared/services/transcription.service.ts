import { apiGet, apiPost } from "@shared/services/apiClient";

export type TranscriptionLang = "vi-VN" | "en-US";

export interface SpeechStatus {
  serverTranscription: boolean;
  model: string | null;
  maxBytes: number;
  languages: string[];
}

export interface TranscriptionResult {
  text: string;
  source: string;
  model: string;
  latencyMs: number;
}

let statusPromise: Promise<SpeechStatus> | null = null;

/**
 * Whether the backend transcribes audio (Gemini). Cached per page load; on failure the caller
 * falls back to the browser's Web Speech API.
 */
export function getSpeechStatus(): Promise<SpeechStatus> {
  if (!statusPromise) {
    statusPromise = apiGet<SpeechStatus>("/speech/status").catch((err: unknown) => {
      statusPromise = null;
      throw err;
    });
  }
  return statusPromise;
}

export function transcribeAudio(audio: Blob, lang: TranscriptionLang = "vi-VN"): Promise<TranscriptionResult> {
  const form = new FormData();
  const ext = audio.type.includes("ogg") ? "ogg" : audio.type.includes("mp4") ? "m4a" : "webm";
  form.append("file", audio, `answer.${ext}`);
  form.append("lang", lang);
  return apiPost<TranscriptionResult>("/speech/transcribe", form, undefined, 60_000);
}
