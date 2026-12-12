import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, apiPost, apiRequest, getAuthToken, getErrorMessage, setAuthToken } from "../apiClient";

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
}

describe("apiClient", () => {
  let fetchMock: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    window.localStorage.clear();
    window.location.hash = "#/dashboard";
    fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("sends the bearer token and JSON body under /api/v1", async () => {
    setAuthToken("tok-123");
    fetchMock.mockResolvedValue(jsonResponse(200, { ok: true }));

    const res = await apiPost<{ ok: boolean }>("/interviews/sessions", { type: "technical" });

    expect(res).toEqual({ ok: true });
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/interviews/sessions");
    const headers = init.headers as Record<string, string>;
    expect(headers.Authorization).toBe("Bearer tok-123");
    expect(headers["Content-Type"]).toBe("application/json");
    expect(init.body).toBe(JSON.stringify({ type: "technical" }));
  });

  it("lets the browser set the multipart boundary for FormData uploads", async () => {
    fetchMock.mockResolvedValue(jsonResponse(200, {}));
    const form = new FormData();
    form.append("lang", "vi-VN");

    await apiPost("/speech/transcribe", form);

    const init = fetchMock.mock.calls[0]![1] as RequestInit;
    expect(init.body).toBe(form);
    expect((init.headers as Record<string, string>)["Content-Type"]).toBeUndefined();
  });

  it("surfaces FastAPI `detail` messages as ApiError", async () => {
    fetchMock.mockResolvedValue(jsonResponse(409, { detail: "Phiên đã kết thúc (BR1)." }));

    const err = await apiRequest("/interviews/sessions/x/turns").catch((e: unknown) => e);

    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).status).toBe(409);
    expect((err as ApiError).message).toBe("Phiên đã kết thúc (BR1).");
    expect(getErrorMessage(err)).toBe("Phiên đã kết thúc (BR1).");
  });

  it("drops an expired session and returns to login on 401", async () => {
    setAuthToken("expired");
    window.localStorage.setItem("devordead.v1.user", "{}");
    fetchMock.mockResolvedValue(jsonResponse(401, { detail: "Token hết hạn" }));

    await expect(apiRequest("/dashboard")).rejects.toMatchObject({ status: 401 });

    expect(getAuthToken()).toBeNull();
    expect(window.localStorage.getItem("devordead.v1.user")).toBeNull();
    expect(window.location.hash).toBe("#/login");
  });

  it("reports network failures and non-JSON responses as network errors", async () => {
    fetchMock.mockRejectedValueOnce(new TypeError("Failed to fetch"));
    await expect(apiRequest("/health")).rejects.toMatchObject({ code: "NETWORK_ERROR", isNetworkError: true });

    fetchMock.mockResolvedValueOnce(new Response("<html></html>", { status: 200, headers: { "content-type": "text/html" } }));
    await expect(apiRequest("/health")).rejects.toMatchObject({ code: "INVALID_API_RESPONSE" });
  });

  it("aborts slow requests with a TIMEOUT error", async () => {
    vi.useFakeTimers();
    fetchMock.mockImplementation(
      (_url: string, init: RequestInit) =>
        new Promise((_resolve, reject) => {
          init.signal?.addEventListener("abort", () => reject(new DOMException("Aborted", "AbortError")));
        }),
    );

    const pending = apiRequest("/slow", { timeoutMs: 1000 }).catch((e: unknown) => e);
    await vi.advanceTimersByTimeAsync(1001);

    expect(await pending).toMatchObject({ code: "TIMEOUT" });
  });
});
