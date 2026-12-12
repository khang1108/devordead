import { apiGet, apiPost } from "@shared/services/apiClient";
import type { CodingProblem, ProgrammingLanguage, SandboxExecutionResult } from "@shared/types";

export function getProblems(signal?: AbortSignal): Promise<CodingProblem[]> {
  return apiGet<CodingProblem[]>("/problems", signal);
}

export function getProblemById(id: string, signal?: AbortSignal): Promise<CodingProblem> {
  return apiGet<CodingProblem>(`/problems/${encodeURIComponent(id)}`, signal);
}

export function runSampleTests(
  problemId: string,
  language: ProgrammingLanguage,
  code: string,
  signal?: AbortSignal,
): Promise<SandboxExecutionResult> {
  return apiPost<SandboxExecutionResult>(
    `/problems/${encodeURIComponent(problemId)}/run`,
    { language, code },
    signal,
    120_000, // Docker compile + hidden tests can exceed the default 10s
  );
}

export function submitSolution(
  problemId: string,
  language: ProgrammingLanguage,
  code: string,
  signal?: AbortSignal,
  examSessionId?: string,
): Promise<SandboxExecutionResult> {
  return apiPost<SandboxExecutionResult>(
    `/problems/${encodeURIComponent(problemId)}/submit`,
    examSessionId ? { language, code, examSessionId } : { language, code },
    signal,
    120_000, // Docker compile + hidden tests can exceed the default 10s
  );
}

export const codingService = {
  getProblems,
  getProblemById,
  runSampleTests,
  submitSolution,
};
