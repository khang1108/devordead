import { beforeEach, describe, expect, it, vi } from "vitest";

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
}

describe("transcription.service", () => {
  let fetchMock: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    // Fresh module per test: the speech status is cached at module level.
    vi.resetModules();
    fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
  });

  it("caches the server STT status and retries after a failure", async () => {
    const { getSpeechStatus } = await import("../transcription.service");
    fetchMock.mockRejectedValueOnce(new TypeError("offline"));
    await expect(getSpeechStatus()).rejects.toBeTruthy();

    fetchMock.mockResolvedValue(
      jsonResponse(200, { serverTranscription: true, model: "gemini-3.5-transcribe", maxBytes: 10, languages: ["vi-VN"] }),
    );
    const first = await getSpeechStatus();
    const second = await getSpeechStatus();

    expect(first.serverTranscription).toBe(true);
    expect(second).toBe(first);
    expect(fetchMock).toHaveBeenCalledTimes(2); // one failure + one success, then cached
  });

  it("uploads the recording as multipart with language and a matching file extension", async () => {
    const { transcribeAudio } = await import("../transcription.service");
    fetchMock.mockResolvedValue(jsonResponse(200, { text: "xin chào", source: "gemini", model: "m", latencyMs: 900 }));
    // happy-dom drops the filename argument, so assert what the service passes to FormData.
    const append = vi.spyOn(FormData.prototype, "append");

    const result = await transcribeAudio(new Blob(["abc"], { type: "audio/ogg;codecs=opus" }), "en-US");

    expect(result.text).toBe("xin chào");
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/speech/transcribe");
    const form = init.body as FormData;
    expect(form.get("lang")).toBe("en-US");
    expect(append).toHaveBeenCalledWith("file", expect.any(Blob), "answer.ogg");
  });
});
