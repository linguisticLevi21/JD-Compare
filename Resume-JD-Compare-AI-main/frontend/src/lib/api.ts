const API_BASE_URL = (
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export class ApiError extends Error {
  status: number;
  errorCode: string;
  detail: string;

  constructor(status: number, errorCode: string, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.errorCode = errorCode;
    this.detail = detail;
  }
}

async function parseErrorResponse(response: Response): Promise<ApiError> {
  try {
    const body = (await response.json()) as {
      error?: string;
      detail?: string;
    };
    return new ApiError(
      response.status,
      body.error || `http_${response.status}`,
      body.detail || response.statusText || "Request failed."
    );
  } catch {
    return new ApiError(
      response.status,
      `http_${response.status}`,
      response.statusText || "Request failed."
    );
  }
}

export interface EducationItem {
  degree: string;
  institution: string;
  graduation_year: string;
  grade: string;
}

export interface ExperienceItem {
  company: string;
  role: string;
  duration: string;
  responsibilities: string[];
}

export interface ProjectItem {
  name: string;
  description: string;
  technologies: string[];
}

export interface CandidateProfile {
  name: string;
  email: string;
  phone: string;
  location: string;
  professional_summary: string;
  skills: string[];
  education: EducationItem[];
  experience: ExperienceItem[];
  projects: ProjectItem[];
  certifications: string[];
}

export interface JobProfile {
  job_title: string;
  company: string;
  location: string;
  employment_type: string;
  experience_required: string;
  education_required: string;
  required_skills: string[];
  preferred_skills: string[];
  responsibilities: string[];
  qualifications: string[];
}

export interface MatchingResult {
  match_score: number;
  matched_skills: string[];
  partially_matched_skills: string[];
  missing_skills: string[];
  experience_analysis: string;
  education_analysis: string;
  strengths: string[];
  concerns: string[];
  overall_analysis: string;
  recommendation: string;
}

export interface ResumeSuggestions {
  summary_suggestion: string;
  skills_to_highlight: string[];
  experience_improvements: string[];
  project_suggestions: string[];
  missing_requirements: string[];
  general_recommendations: string[];
  important_note: string;
}

export interface UsageSummary {
  llm_calls: number;
  models: string[];
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  estimated_cost_usd: number | null;
}

export interface AnalyzeMetrics {
  usage_summary?: UsageSummary;
  [nodeName: string]: unknown;
}

export interface AnalyzeResponse {
  success: boolean;
  candidate_id: string | null;
  candidate: CandidateProfile;
  job: JobProfile;
  matching: MatchingResult;
  suggestions: ResumeSuggestions;
  resume_evidence: Record<string, Array<Record<string, unknown>>>;
  metrics: AnalyzeMetrics;
}

export interface HealthResponse {
  status: string;
  llm_model: string;
  llm_base_url: string;
  qdrant_mode: string;
  sqlite_ready: boolean;
}

export interface ApplicationEmail {
  recipient: string;
  subject: string;
  email_body: string;
  key_highlights: string[];
}

export interface EmailRequest {
  recipient: string;
  candidate_profile: CandidateProfile;
  job_profile: JobProfile;
  matching_result: MatchingResult;
}

export interface EmailResponse {
  success: boolean;
  application_email: ApplicationEmail;
  usage: Record<string, unknown>;
}

export type ScamSeverity = "low" | "medium" | "high";
export type ScamVerdict = "Looks OK" | "Be careful" | "Likely scam";

export interface ScamFlag {
  rule: string;
  severity: ScamSeverity;
  quote: string;
  explanation: string;
  source: "rule" | "llm";
}

export interface ScamCheckResponse {
  risk_score: number;
  verdict: ScamVerdict;
  flags: ScamFlag[];
  breakdown: {
    rule_points?: number;
    llm_points?: number;
    rule_flag_count?: number;
    llm_flag_count?: number;
    severity_counts?: Record<ScamSeverity, number>;
  };
}

export type DocType =
  | "project_readme"
  | "internship_note"
  | "certificate"
  | "achievement"
  | "general";

export interface ProfileDocumentInfo {
  source_file: string;
  doc_type: string;
  chunk_count: number;
}

export interface BulletSource {
  file: string;
  section: string;
  snippet: string;
}

export interface TailoredBullet {
  requirement: string;
  text: string;
  sources: BulletSource[];
}

export interface RequirementGap {
  requirement: string;
}

export interface TailorResponse {
  bullets: TailoredBullet[];
  gaps: RequirementGap[];
}

export const APPLICATION_STATUSES = [
  "Saved",
  "Applied",
  "OA Pending",
  "OA Done",
  "Interview",
  "Offer",
  "Rejected",
] as const;

export type ApplicationStatus = (typeof APPLICATION_STATUSES)[number];

export interface StatusHistoryEntry {
  id: number;
  application_id: string;
  from_status: string | null;
  to_status: ApplicationStatus;
  changed_at: string;
}

export interface ApplicationRecord {
  id: string;
  company: string;
  role: string;
  jd_text: string;
  match_score: number | null;
  scam_risk: number | null;
  deadline: string | null;
  status: ApplicationStatus;
  notes: string;
  source_url: string;
  created_at: string;
  updated_at: string;
  history: StatusHistoryEntry[];
}

export interface DeadlineApplication extends ApplicationRecord {
  days_remaining: number;
  is_overdue: boolean;
}

export interface CreateApplicationRequest {
  company: string;
  role: string;
  jd_text?: string;
  match_score?: number | null;
  scam_risk?: number | null;
  deadline?: string | null;
  status?: ApplicationStatus;
  notes?: string;
  source_url?: string;
}

export interface UpdateApplicationRequest {
  status?: ApplicationStatus;
  company?: string;
  role?: string;
  jd_text?: string;
  match_score?: number | null;
  scam_risk?: number | null;
  deadline?: string | null;
  notes?: string;
  source_url?: string;
}

export async function checkHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE_URL}/api/health`);
  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json() as Promise<HealthResponse>;
}

export async function analyzeResume(
  resumeFile: File,
  jdText: string
): Promise<AnalyzeResponse> {
  const formData = new FormData();
  formData.append("resume", resumeFile);
  formData.append("jd_text", jdText);

  const response = await fetch(`${API_BASE_URL}/api/analyze`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json() as Promise<AnalyzeResponse>;
}

export async function generateEmail(
  payload: EmailRequest
): Promise<EmailResponse> {
  const response = await fetch(`${API_BASE_URL}/api/email`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json() as Promise<EmailResponse>;
}

export async function checkScamJd(jdText: string): Promise<ScamCheckResponse> {
  const response = await fetch(`${API_BASE_URL}/api/scam-check`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ jd_text: jdText }),
  });

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json() as Promise<ScamCheckResponse>;
}

export async function listProfileDocuments(): Promise<{
  documents: ProfileDocumentInfo[];
}> {
  const response = await fetch(`${API_BASE_URL}/api/profile/documents`);
  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json() as Promise<{ documents: ProfileDocumentInfo[] }>;
}

export async function uploadProfileDocuments(
  files: File[],
  docType: DocType
): Promise<{ success: boolean; uploaded: ProfileDocumentInfo[] }> {
  const formData = new FormData();
  files.forEach((file) => formData.append("files", file));
  formData.append("doc_type", docType);

  const response = await fetch(`${API_BASE_URL}/api/profile/documents`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json() as Promise<{
    success: boolean;
    uploaded: ProfileDocumentInfo[];
  }>;
}

export async function deleteProfileDocument(
  fileName: string
): Promise<{ success: boolean; deleted_file: string }> {
  const response = await fetch(
    `${API_BASE_URL}/api/profile/documents/${encodeURIComponent(fileName)}`,
    { method: "DELETE" }
  );

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json() as Promise<{ success: boolean; deleted_file: string }>;
}

export async function tailorProfileToJd(
  jdText: string
): Promise<TailorResponse> {
  const response = await fetch(`${API_BASE_URL}/api/profile/tailor`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ jd_text: jdText }),
  });

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json() as Promise<TailorResponse>;
}

export async function listApplications(params?: {
  status?: string;
  company?: string;
}): Promise<{ applications: ApplicationRecord[] }> {
  const search = new URLSearchParams();
  if (params?.status) search.set("status", params.status);
  if (params?.company) search.set("company", params.company);
  const qs = search.toString();
  const response = await fetch(
    `${API_BASE_URL}/api/applications${qs ? `?${qs}` : ""}`
  );
  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json() as Promise<{ applications: ApplicationRecord[] }>;
}

export async function createApplication(
  payload: CreateApplicationRequest
): Promise<ApplicationRecord> {
  const response = await fetch(`${API_BASE_URL}/api/applications`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json() as Promise<ApplicationRecord>;
}

export async function updateApplication(
  applicationId: string,
  payload: UpdateApplicationRequest
): Promise<ApplicationRecord> {
  const response = await fetch(
    `${API_BASE_URL}/api/applications/${encodeURIComponent(applicationId)}`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }
  );
  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json() as Promise<ApplicationRecord>;
}

export async function deleteApplication(
  applicationId: string
): Promise<{ success: boolean; deleted_id: string }> {
  const response = await fetch(
    `${API_BASE_URL}/api/applications/${encodeURIComponent(applicationId)}`,
    { method: "DELETE" }
  );
  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json() as Promise<{ success: boolean; deleted_id: string }>;
}

export async function listUpcomingDeadlines(
  days = 7,
  includeOverdue = true
): Promise<{ deadlines: DeadlineApplication[] }> {
  const search = new URLSearchParams({
    days: String(days),
    include_overdue: String(includeOverdue),
  });
  const response = await fetch(
    `${API_BASE_URL}/api/applications/deadlines?${search.toString()}`
  );
  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json() as Promise<{ deadlines: DeadlineApplication[] }>;
}

export async function deleteAllData(): Promise<{
  success: boolean;
  cleared: Record<string, unknown>;
}> {
  const response = await fetch(`${API_BASE_URL}/api/data`, {
    method: "DELETE",
  });
  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json() as Promise<{
    success: boolean;
    cleared: Record<string, unknown>;
  }>;
}
