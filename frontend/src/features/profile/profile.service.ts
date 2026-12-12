import { apiDelete, apiGet, apiPost, apiPut } from "@shared/services/apiClient";
import type { CvJdAnalysisResult, ExtractedSkill, ProfileContextStatus, TargetProfile } from "@shared/types";

export function getTargetProfile(signal?: AbortSignal): Promise<TargetProfile> {
  return apiGet<TargetProfile>("/profile/target", signal);
}

export function saveTargetProfile(profile: TargetProfile): Promise<TargetProfile> {
  return apiPut<TargetProfile>("/profile/target", profile);
}

export function analyzeCvJd(formData: FormData): Promise<CvJdAnalysisResult> {
  // LLM extraction of a full CV + JD can take tens of seconds.
  return apiPost<CvJdAnalysisResult>("/profile/cv-jd/analyze", formData, undefined, 90_000);
}

export function getContext(signal?: AbortSignal): Promise<ProfileContextStatus> {
  return apiGet<ProfileContextStatus>("/profile/context", signal);
}

export function deleteContext(): Promise<void> {
  return apiDelete<void>("/profile/context");
}

export function saveSkills(skills: ExtractedSkill[]): Promise<{ skills: ExtractedSkill[] }> {
  return apiPut<{ skills: ExtractedSkill[] }>("/profile/skills", { skills });
}

export const profileService = {
  getTargetProfile,
  saveTargetProfile,
  analyzeCvJd,
  getContext,
  deleteContext,
  saveSkills,
};
