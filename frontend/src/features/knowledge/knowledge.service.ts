import { apiGet, apiPost } from "@shared/services/apiClient";
import type { KnowledgeDomain, VoiceAnswerEvaluation, VoiceSessionData } from "@shared/types";

export interface KnowledgeTreeParams {
  role?: string;
  level?: string;
}

export interface EvaluateVoiceAnswerPayload {
  topicId: string;
  questionIndex: number;
  question: string;
  isFollowUp?: boolean;
  transcript?: string;
  inputSource?: "speech" | "text";
  durationSec?: number;
}

export function getKnowledgeTree(
  params?: KnowledgeTreeParams,
  signal?: AbortSignal,
): Promise<KnowledgeDomain[]> {
  const qs = new URLSearchParams();
  if (params?.role) qs.set("role", params.role);
  if (params?.level) qs.set("level", params.level);
  const query = qs.toString();
  return apiGet<KnowledgeDomain[]>(query ? `/knowledge/tree?${query}` : "/knowledge/tree", signal);
}

export function getVoiceSession(topicId: string, signal?: AbortSignal): Promise<VoiceSessionData> {
  return apiGet<VoiceSessionData>(`/knowledge/topics/${encodeURIComponent(topicId)}/voice-session`, signal);
}

export function evaluateVoiceAnswer(
  payload: EvaluateVoiceAnswerPayload,
  signal?: AbortSignal,
): Promise<VoiceAnswerEvaluation> {
  // Speech is transcribed in the browser (Web Speech API); only text + its source are sent (AT02).
  return apiPost<VoiceAnswerEvaluation>(
    "/knowledge/voice/evaluate",
    {
      topicId: payload.topicId,
      questionIndex: payload.questionIndex,
      question: payload.question,
      isFollowUp: Boolean(payload.isFollowUp),
      transcript: payload.transcript ?? "",
      inputSource: payload.inputSource ?? "text",
      durationSec: payload.durationSec ?? 0,
    },
    signal,
    60_000,
  );
}

export const knowledgeService = {
  getKnowledgeTree,
  getVoiceSession,
  evaluateVoiceAnswer,
};
