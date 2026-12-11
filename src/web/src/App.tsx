import { useCallback, useEffect, useState } from "react";
import {
  ApiError,
  getMeeting,
  listMeetings,
  subscribeStatus,
  uploadMeeting,
  type MeetingDetail,
  type MeetingSummary,
  type Status,
} from "./api";
import { formatMs } from "./format";
import { t, type Key, type Lang } from "./i18n";

export function App() {
  const [lang, setLang] = useState<Lang>("ru");
  const [selected, setSelected] = useState<string | null>(null);
  const [meetings, setMeetings] = useState<MeetingSummary[]>([]);
  const tr = (k: Key) => t[lang][k];

  const refresh = useCallback(() => {
    listMeetings().then(setMeetings).catch(() => setMeetings([]));
  }, []);
  useEffect(refresh, [refresh]);

  return (
    <main>
      <header>
        <h1>{tr("appTitle")}</h1>
        <select value={lang} onChange={(e) => setLang(e.target.value as Lang)} aria-label="lang">
          <option value="kk">Қазақша</option>
          <option value="ru">Русский</option>
          <option value="en">English</option>
        </select>
      </header>
      <p className="note">{tr("skeletonNote")}</p>
      {selected ? (
        <MeetingView id={selected} tr={tr} onBack={() => { setSelected(null); refresh(); }} />
      ) : (
        <>
          <UploadForm tr={tr} onUploaded={(m) => { refresh(); setSelected(m.id); }} />
          <MeetingList meetings={meetings} tr={tr} onOpen={setSelected} />
        </>
      )}
    </main>
  );
}

type Tr = (k: Key) => string;

function StatusBadge({ status, tr }: { status: Status; tr: Tr }) {
  return <span className={`badge ${status}`} data-testid="status">{tr(`status_${status}`)}</span>;
}

function UploadForm({ tr, onUploaded }: { tr: Tr; onUploaded: (m: MeetingSummary) => void }) {
  const [title, setTitle] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      onUploaded(await uploadMeeting(title, consent, file));
    } catch (err) {
      const code = err instanceof ApiError ? `err_${err.code}` : "err_generic";
      setError(code in t.ru ? tr(code as Key) : tr("err_generic"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="card">
      <h2>{tr("upload")}</h2>
      <label>
        {tr("title")}
        <input value={title} onChange={(e) => setTitle(e.target.value)} required maxLength={200} />
      </label>
      <label>
        {tr("file")}
        <input type="file" accept="audio/*,.webm" required
          onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
      </label>
      <label className="row">
        <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
        {tr("consent")}
      </label>
      <button type="submit" disabled={busy || !consent || !file || !title.trim()}>
        {busy ? tr("sending") : tr("submit")}
      </button>
      {error && <p className="error" role="alert">{error}</p>}
    </form>
  );
}

function MeetingList({ meetings, tr, onOpen }: {
  meetings: MeetingSummary[]; tr: Tr; onOpen: (id: string) => void;
}) {
  return (
    <section className="card">
      <h2>{tr("meetings")}</h2>
      {meetings.length === 0 ? <p>{tr("empty")}</p> : (
        <ul className="list">
          {meetings.map((m) => (
            <li key={m.id}>
              <button className="link" onClick={() => onOpen(m.id)}>{m.title}</button>
              <StatusBadge status={m.status} tr={tr} />
              <small>{new Date(m.created_at).toLocaleString()}</small>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function MeetingView({ id, tr, onBack }: { id: string; tr: Tr; onBack: () => void }) {
  const [meeting, setMeeting] = useState<MeetingDetail | null>(null);
  const [status, setStatus] = useState<Status | null>(null);

  useEffect(() => {
    getMeeting(id).then((m) => { setMeeting(m); setStatus(m.status); });
    // Live progress over SSE (PostgreSQL LISTEN/NOTIFY behind it).
    return subscribeStatus(id, (s) => {
      if (s === "done" || s === "failed") {
        // Show the final status together with the transcript, not before it.
        getMeeting(id).then((m) => { setMeeting(m); setStatus(m.status); });
      } else {
        setStatus(s);
      }
    });
  }, [id]);

  if (!meeting || !status) return null;
  return (
    <section className="card">
      <button className="link" onClick={onBack}>{tr("back")}</button>
      <h2>{meeting.title} <StatusBadge status={status} tr={tr} /></h2>
      {meeting.error_code && <p className="error">{meeting.error_code}</p>}
      <h3>{tr("transcript")}</h3>
      <ol className="transcript" data-testid="transcript">
        {meeting.segments.map((s) => (
          <li key={s.idx}>
            <time>{formatMs(s.start_ms)}–{formatMs(s.end_ms)}</time>
            <strong>{s.speaker}</strong>
            <span>{s.text}</span>
          </li>
        ))}
      </ol>
    </section>
  );
}
