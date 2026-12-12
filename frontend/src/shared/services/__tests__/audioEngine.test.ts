import { describe, expect, it, vi } from "vitest";
import { isSpeechRecognitionSupported, startAudioRecording, startSpeechRecognition } from "../audioEngine";

type ResultLike = { isFinal: boolean; 0: { transcript: string } };

class FakeRecognition {
  static last: FakeRecognition | null = null;
  lang = "";
  continuous = false;
  interimResults = false;
  starts = 0;
  onresult: ((ev: { resultIndex: number; results: ResultLike[] }) => void) | null = null;
  onerror: ((ev: { error: string }) => void) | null = null;
  onend: (() => void) | null = null;
  constructor() {
    FakeRecognition.last = this;
  }
  start() {
    this.starts += 1;
  }
  stop() {
    this.onend?.();
  }
  emit(resultIndex: number, results: Array<[string, boolean]>) {
    this.onresult?.({ resultIndex, results: results.map(([t, f]) => ({ isFinal: f, 0: { transcript: t } })) });
  }
}

describe("startSpeechRecognition (browser fallback)", () => {
  it("returns null when the Web Speech API is missing", () => {
    expect(isSpeechRecognitionSupported()).toBe(false);
    expect(startSpeechRecognition({ onText: () => undefined })).toBeNull();
  });

  it("keeps typed text, combines final + interim results and restarts after silence", () => {
    vi.stubGlobal("webkitSpeechRecognition", FakeRecognition);
    const texts: string[] = [];
    const onEnd = vi.fn();

    const handle = startSpeechRecognition({ lang: "en-US", initialText: "Situation:", onText: (t) => texts.push(t), onEnd });
    const rec = FakeRecognition.last!;
    expect(rec.lang).toBe("en-US");
    expect(rec.continuous && rec.interimResults).toBe(true);

    rec.emit(0, [["our API", false]]);
    rec.emit(0, [["our API was slow.", true]]);
    expect(texts).toEqual(["Situation: our API", "Situation: our API was slow."]);

    rec.onend?.(); // Chrome ends continuous recognition after a pause
    expect(rec.starts).toBe(2);
    expect(onEnd).not.toHaveBeenCalled();

    handle!.stop();
    expect(onEnd).toHaveBeenCalledTimes(1);
  });

  it("maps recognition errors to Vietnamese messages and ignores aborts", () => {
    vi.stubGlobal("webkitSpeechRecognition", FakeRecognition);
    const onError = vi.fn();
    startSpeechRecognition({ onText: () => undefined, onError });
    FakeRecognition.last!.onerror?.({ error: "aborted" });
    FakeRecognition.last!.onerror?.({ error: "not-allowed" });
    expect(onError).toHaveBeenCalledTimes(1);
    expect(onError.mock.calls[0]![0]).toContain("quyền micro");
  });
});

describe("startAudioRecording (server transcription)", () => {
  class FakeMediaRecorder {
    static isTypeSupported = (t: string) => t === "audio/webm;codecs=opus";
    state: "inactive" | "recording" = "inactive";
    mimeType: string;
    options: { mimeType?: string; audioBitsPerSecond?: number };
    ondataavailable: ((ev: { data: Blob }) => void) | null = null;
    onstop: (() => void) | null = null;
    constructor(_stream: MediaStream, options: { mimeType?: string; audioBitsPerSecond?: number }) {
      this.options = options;
      this.mimeType = options.mimeType ?? "";
      recorders.push(this);
    }
    start() {
      this.state = "recording";
    }
    stop() {
      this.state = "inactive";
      this.ondataavailable?.({ data: new Blob(["chunk"], { type: this.mimeType }) });
      this.onstop?.();
    }
  }
  const recorders: FakeMediaRecorder[] = [];

  it("records compressed Opus and returns one blob, leaving a borrowed stream running", async () => {
    vi.stubGlobal("MediaRecorder", FakeMediaRecorder);
    const track = { stop: vi.fn() };
    const stream = { getTracks: () => [track] } as unknown as MediaStream;
    Object.defineProperty(navigator, "mediaDevices", { value: { getUserMedia: vi.fn() }, configurable: true });

    const handle = await startAudioRecording(stream);
    const rec = recorders.at(-1)!;
    expect(rec.options).toEqual({ mimeType: "audio/webm;codecs=opus", audioBitsPerSecond: 32_000 });

    const blob = await handle.stop();
    expect(blob?.type).toBe("audio/webm;codecs=opus");
    expect(blob?.size).toBeGreaterThan(0);
    expect(track.stop).not.toHaveBeenCalled();
  });

  it("opens and releases its own microphone when no stream is passed", async () => {
    vi.stubGlobal("MediaRecorder", FakeMediaRecorder);
    const track = { stop: vi.fn() };
    const getUserMedia = vi.fn().mockResolvedValue({ getTracks: () => [track] });
    Object.defineProperty(navigator, "mediaDevices", { value: { getUserMedia }, configurable: true });

    const handle = await startAudioRecording();
    handle.cancel();

    expect(getUserMedia).toHaveBeenCalledTimes(1);
    expect(track.stop).toHaveBeenCalledTimes(1);
  });
});
