import type { Difficulty, ProgrammingLanguage } from "./common";
import type { SandboxExecutionResult } from "./coding";

export type InterviewMode = "hr" | "technical";

export type InterviewDuration = 15 | 30 | 45;

export interface InterviewConfig {
  mode: InterviewMode;
  duration: InterviewDuration;
  difficulty: Difficulty;
  useCv: boolean;
}

export type TranscriptSpeaker = "ai" | "you" | "hint";

export interface TranscriptTurn {
  id?: string;
  who: TranscriptSpeaker;
  text: string;
  timestamp?: string;
  /** How the candidate produced the turn (speech recognition or typing). */
  source?: "speech" | "text";
}

export interface StarCriterion {
  key: "S" | "T" | "A" | "R";
  name: string;
  vi: string;
  hint: string;
}

export interface InterviewSession {
  sessionId: string;
  mode: InterviewMode;
  duration: InterviewDuration;
  difficulty: Difficulty;
  useCv: boolean;
  plan: string[];
  problemId?: string;
  startedAt: string;
  initialTurns: TranscriptTurn[];
  /** Server-fixed hard-stop deadline (BR1); reconnecting never extends it. */
  deadlineAt: string;
  serverTime: string;
  remainingSec: number;
  status: "active" | "finalized";
  stageIndex: number;
  turns: TranscriptTurn[];
  code?: string | null;
  language?: ProgrammingLanguage | null;
  reportId?: string | null;
  starCovered?: Partial<Record<"S" | "T" | "A" | "R", boolean>> | null;
}

export interface SessionSnapshot {
  sessionId?: string;
  mode: InterviewMode;
  duration: InterviewDuration;
  difficulty?: Difficulty;
  reason: "hard-stop" | "early-end";
  endedAt: string;
  turns: TranscriptTurn[];
  code?: string;
  language?: ProgrammingLanguage;
  problemTitle?: string;
  sandboxResult?: SandboxExecutionResult | null;
  reportId?: string | null;
}
