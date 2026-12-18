// Thin client for the FastAPI backend (see /api/openapi.json).

export type Status = "queued" | "processing" | "done" | "failed";
export type StageStatus =
  | "not_started" | "pending" | "running" | "done" | "failed" | "skipped" | "not_configured";
export const STAGES = ["asr", "diarization", "analysis"] as const;
export type Stage = (typeof STAGES)[number];

export interface MeetingSummary {
  id: string;
  title: string;
  status: Status;
  error_code: string | null;
  media_format: string;
  created_at: string;
  asr_status: StageStatus;
  diarization_status: StageStatus;
  diarization_error_code: string | null;
  analysis_status: StageStatus;
}

export type StatusEvent = Pick<
  MeetingSummary, "status" | "error_code" | "asr_status" | "diarization_status" | "analysis_status"
>;

export interface Segment {
  idx: number;
  start_ms: number;
  end_ms: number;
  speaker: string;
  speaker_source: "asr" | "diarization" | "manual";
  language: string | null;
  text: string;
}

export interface MeetingDetail extends MeetingSummary {
  original_filename: string;
  media_size_bytes: number;
  media_sha256: string;
  segments: Segment[];
}

export type Role = "administrator" | "member" | "viewer" | "auditor";
export const ROLES: Role[] = ["administrator", "member", "viewer", "auditor"];

export interface Me {
  id: string;
  workspace_id: string;
  workspace_name: string;
  login: string;
  display_name: string;
  role: Role;
}

export interface UserRow {
  id: string;
  login: string;
  display_name: string;
  role: Role;
  is_active: boolean;
  locked: boolean;
  created_at: string;
}

export interface AuditEvent {
  id: number;
  at: string;
  actor_id: string | null;
  actor_login: string | null;
  action: string;
  object_type: string | null;
  object_id: string | null;
  details: Record<string, unknown>;
}

export class ApiError extends Error {
  constructor(public status: number, public code: string) {
    super(code);
  }
}

// Called when the server says the session is missing or expired (FR-14).
let onUnauthorized: () => void = () => {};
export function setUnauthorizedHandler(fn: () => void) {
  onUnauthorized = fn;
}

// ADR-001: state-changing requests carry this header (CSRF protection);
// the session itself is an HttpOnly cookie that JavaScript never sees.
const CSRF = { "X-CSRF-Protection": "1" };

function send(url: string, method: string, body?: unknown): Promise<Response> {
  const isForm = body instanceof FormData;
  return fetch(url, {
    method,
    credentials: "same-origin",
    headers: isForm || body === undefined ? CSRF : { ...CSRF, "Content-Type": "application/json" },
    body: isForm ? body : body === undefined ? undefined : JSON.stringify(body),
  });
}

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let code = `http_${res.status}`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") code = body.detail;
    } catch {
      /* not JSON */
    }
    if (res.status === 401 && code !== "invalid_credentials") onUnauthorized();
    throw new ApiError(res.status, code);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export async function login(loginName: string, password: string) {
  return json<Me>(await send("/api/auth/login", "POST", { login: loginName, password }));
}

export async function logout() {
  return json<void>(await send("/api/auth/logout", "POST"));
}

/** The signed-in user, or null without a valid session. */
export async function getMe(): Promise<Me | null> {
  const res = await fetch("/api/auth/me", { credentials: "same-origin" });
  if (res.status === 401) return null;
  return json<Me>(res);
}

export async function listUsers() {
  return json<UserRow[]>(await fetch("/api/users"));
}

export async function createUser(u: {
  login: string; display_name: string; password: string; role: Role;
}) {
  return json<UserRow>(await send("/api/users", "POST", u));
}

export async function updateUser(
  id: string,
  patch: Partial<{ role: Role; is_active: boolean; unlock: boolean; password: string }>,
) {
  return json<UserRow>(await send(`/api/users/${id}`, "PATCH", patch));
}

export async function listAudit(action?: string) {
  const q = action ? `?action=${encodeURIComponent(action)}` : "";
  return json<AuditEvent[]>(await fetch(`/api/audit${q}`));
}

export async function uploadMeeting(title: string, consent: boolean, file: File) {
  const form = new FormData();
  form.append("title", title);
  form.append("consent", String(consent));
  form.append("file", file);
  return json<MeetingSummary>(await send("/api/meetings", "POST", form));
}

export async function listMeetings() {
  return json<MeetingSummary[]>(await fetch("/api/meetings"));
}

export async function getMeeting(id: string) {
  return json<MeetingDetail>(await fetch(`/api/meetings/${id}`));
}

export function subscribeStatus(id: string, onEvent: (e: StatusEvent) => void): () => void {
  const es = new EventSource(`/api/meetings/${id}/events`);
  es.addEventListener("status", (e) => {
    const event = JSON.parse((e as MessageEvent).data) as StatusEvent;
    onEvent(event);
    if (event.status === "done" || event.status === "failed") es.close();
  });
  return () => es.close();
}
