// Thin client for the FastAPI backend (see /api/openapi.json).

export type Status = "queued" | "processing" | "done" | "failed";

export interface MeetingSummary {
  id: string;
  title: string;
  status: Status;
  error_code: string | null;
  media_format: string;
  created_at: string;
}

export interface Segment {
  idx: number;
  start_ms: number;
  end_ms: number;
  speaker: string;
  language: string | null;
  text: string;
}

export interface MeetingDetail extends MeetingSummary {
  original_filename: string;
  media_size_bytes: number;
  media_sha256: string;
  segments: Segment[];
}

export class ApiError extends Error {
  constructor(public status: number, public code: string) {
    super(code);
  }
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
    throw new ApiError(res.status, code);
  }
  return res.json() as Promise<T>;
}

export async function uploadMeeting(title: string, consent: boolean, file: File) {
  const form = new FormData();
  form.append("title", title);
  form.append("consent", String(consent));
  form.append("file", file);
  return json<MeetingSummary>(await fetch("/api/meetings", { method: "POST", body: form }));
}

export async function listMeetings() {
  return json<MeetingSummary[]>(await fetch("/api/meetings"));
}

export async function getMeeting(id: string) {
  return json<MeetingDetail>(await fetch(`/api/meetings/${id}`));
}

export function subscribeStatus(id: string, onStatus: (s: Status) => void): () => void {
  const es = new EventSource(`/api/meetings/${id}/events`);
  es.addEventListener("status", (e) => {
    const status = JSON.parse((e as MessageEvent).data).status as Status;
    onStatus(status);
    if (status === "done" || status === "failed") es.close();
  });
  return () => es.close();
}
