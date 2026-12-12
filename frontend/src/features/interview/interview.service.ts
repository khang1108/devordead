import { apiGet, apiPost, apiPut, buildWsUrl, getAuthToken } from "@shared/services/apiClient";
import type {
  InterviewConfig,
  InterviewSession,
  ProgrammingLanguage,
  SandboxExecutionResult,
  TranscriptTurn,
} from "@shared/types";

export interface SendTurnResponse {
  turn?: TranscriptTurn;
  reply?: TranscriptTurn;
  stageIndex?: number;
  latencyMs?: number;
  starCovered?: Partial<Record<"S" | "T" | "A" | "R", boolean>>;
}

export interface RequestHintResponse {
  hint: TranscriptTurn;
  hintsUsed?: number;
}

export interface FinalizeSessionResponse {
  snapshotId?: string;
  reportId?: string | null;
  finalizedAt?: string;
  alreadyFinalized?: boolean;
  status?: string;
}

export interface FinalizePayload {
  reason: "hard-stop" | "early-end";
  code?: string;
  language?: ProgrammingLanguage;
}

export const interviewService = {
  createSession(config: InterviewConfig, signal?: AbortSignal): Promise<InterviewSession> {
    return apiPost<InterviewSession>("/interviews/sessions", config, signal);
  },

  getSession(sessionId: string, signal?: AbortSignal): Promise<InterviewSession> {
    return apiGet<InterviewSession>(`/interviews/sessions/${encodeURIComponent(sessionId)}`, signal);
  },

  sendTurn(
    sessionId: string,
    text: string,
    inputSource: "speech" | "text" = "text",
    signal?: AbortSignal,
  ): Promise<SendTurnResponse> {
    return apiPost<SendTurnResponse>(
      `/interviews/sessions/${encodeURIComponent(sessionId)}/turns`,
      { text, inputSource },
      signal,
      60_000,
    );
  },

  /** Persist the editor content server-side so a hard stop grades the latest code (BR1). */
  saveCode(sessionId: string, code: string, language: ProgrammingLanguage, signal?: AbortSignal): Promise<{ savedAt: string }> {
    return apiPut<{ savedAt: string }>(
      `/interviews/sessions/${encodeURIComponent(sessionId)}/code`,
      { code, language },
      signal,
    );
  },

  runCode(
    sessionId: string,
    code: string,
    language: ProgrammingLanguage,
    mode: "run" | "submit",
    signal?: AbortSignal,
  ): Promise<SandboxExecutionResult> {
    return apiPost<SandboxExecutionResult>(
      `/interviews/sessions/${encodeURIComponent(sessionId)}/run`,
      { code, language, mode },
      signal,
      120_000,
    );
  },

  requestHint(sessionId: string, signal?: AbortSignal): Promise<RequestHintResponse> {
    return apiPost<RequestHintResponse>(
      `/interviews/sessions/${encodeURIComponent(sessionId)}/hint`,
      {},
      signal,
    );
  },

  finalizeSession(
    sessionId: string,
    payload: FinalizePayload,
    signal?: AbortSignal,
  ): Promise<FinalizeSessionResponse> {
    return apiPost<FinalizeSessionResponse>(
      `/interviews/sessions/${encodeURIComponent(sessionId)}/finalize`,
      payload,
      signal,
      30_000,
    );
  },

  getInterviewWsUrl(sessionId: string): string {
    const token = getAuthToken();
    const base = buildWsUrl(`/interviews/sessions/${encodeURIComponent(sessionId)}`);
    return token ? `${base}?token=${encodeURIComponent(token)}` : base;
  },
};
