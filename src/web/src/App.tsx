import { useCallback, useEffect, useState } from "react";
import {
  ApiError,
  createUser,
  getMe,
  getMeeting,
  listAudit,
  listMeetings,
  listUsers,
  login,
  logout,
  ROLES,
  setUnauthorizedHandler,
  STAGES,
  subscribeStatus,
  updateUser,
  uploadMeeting,
  type AuditEvent,
  type Me,
  type MeetingDetail,
  type MeetingSummary,
  type Role,
  type StageStatus,
  type Status,
  type StatusEvent,
  type UserRow,
} from "./api";
import { formatMs } from "./format";
import { t, type Key, type Lang } from "./i18n";

export function App() {
  const [lang, setLang] = useState<Lang>("ru");
  // undefined: still asking the server; null: not signed in.
  const [me, setMe] = useState<Me | null | undefined>(undefined);
  const tr = (k: Key) => t[lang][k];

  useEffect(() => {
    setUnauthorizedHandler(() => setMe(null));
    getMe().then(setMe).catch(() => setMe(null));
  }, []);

  return (
    <main>
      <header>
        <h1>{tr("appTitle")}</h1>
        {me && (
          <span className="who" data-testid="who">
            {me.display_name} · {tr(`role_${me.role}`)} · {me.workspace_name}
            <button className="link" onClick={() => logout().finally(() => setMe(null))}>
              {tr("logout")}
            </button>
          </span>
        )}
        <select value={lang} onChange={(e) => setLang(e.target.value as Lang)} aria-label="lang">
          <option value="kk">Қазақша</option>
          <option value="ru">Русский</option>
          <option value="en">English</option>
        </select>
      </header>
      <p className="note">{tr("skeletonNote")}</p>
      {me === null && <LoginForm tr={tr} onSignedIn={setMe} />}
      {me && <Home me={me} tr={tr} />}
    </main>
  );
}

// What each role sees follows the permission matrix of the API (06 §1):
// the UI only hides what the API would refuse anyway (E2E-05).
function Home({ me, tr }: { me: Me; tr: Tr }) {
  const [selected, setSelected] = useState<string | null>(null);
  const [meetings, setMeetings] = useState<MeetingSummary[]>([]);
  const seesMeetings = me.role !== "auditor";
  const readsContent = me.role === "member" || me.role === "viewer";

  const refresh = useCallback(() => {
    if (seesMeetings) listMeetings().then(setMeetings).catch(() => setMeetings([]));
  }, [seesMeetings]);
  useEffect(refresh, [refresh]);

  if (selected && readsContent) {
    return <MeetingView id={selected} tr={tr} onBack={() => { setSelected(null); refresh(); }} />;
  }
  return (
    <>
      {me.role === "member" && (
        <UploadForm tr={tr} onUploaded={(m) => { refresh(); setSelected(m.id); }} />
      )}
      {seesMeetings && (
        <MeetingList meetings={meetings} tr={tr} onOpen={readsContent ? setSelected : undefined} />
      )}
      {me.role === "administrator" && <UsersPanel me={me} tr={tr} />}
      {(me.role === "administrator" || me.role === "auditor") && <AuditPanel tr={tr} />}
    </>
  );
}

function errorText(err: unknown, tr: Tr): string {
  const code = err instanceof ApiError ? `err_${err.code}` : "err_generic";
  return code in t.ru ? tr(code as Key) : tr("err_generic");
}

function LoginForm({ tr, onSignedIn }: { tr: Tr; onSignedIn: (me: Me) => void }) {
  const [loginName, setLoginName] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      onSignedIn(await login(loginName, password));
    } catch (err) {
      setError(errorText(err, tr));
    } finally {
      setBusy(false);
      setPassword("");
    }
  }

  return (
    <form onSubmit={submit} className="card" aria-labelledby="login-h">
      <h2 id="login-h">{tr("signIn")}</h2>
      <label>
        {tr("login")}
        <input value={loginName} onChange={(e) => setLoginName(e.target.value)} required
          autoComplete="username" />
      </label>
      <label>
        {tr("password")}
        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)}
          required autoComplete="current-password" />
      </label>
      <button type="submit" disabled={busy || !loginName || !password}>{tr("signIn")}</button>
      {error && <p className="error" role="alert">{error}</p>}
    </form>
  );
}

function UsersPanel({ me, tr }: { me: Me; tr: Tr }) {
  const [users, setUsers] = useState<UserRow[]>([]);
  const [form, setForm] = useState({ login: "", display_name: "", password: "", role: "member" as Role });
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(() => {
    listUsers().then(setUsers).catch(() => setUsers([]));
  }, []);
  useEffect(refresh, [refresh]);

  async function run(action: Promise<unknown>) {
    setError(null);
    try {
      await action;
      refresh();
    } catch (err) {
      setError(errorText(err, tr));
    }
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    await run(createUser(form));
    setForm({ ...form, login: "", display_name: "", password: "" });
  }

  return (
    <section className="card" data-testid="users">
      <h2>{tr("users")}</h2>
      <table>
        <thead>
          <tr><th>{tr("login")}</th><th>{tr("displayName")}</th><th>{tr("role")}</th><th /></tr>
        </thead>
        <tbody>
          {users.map((u) => (
            <tr key={u.id} className={u.is_active ? "" : "inactive"}>
              <td>{u.login}</td>
              <td>{u.display_name}</td>
              <td>
                <select value={u.role} disabled={u.id === me.id} aria-label={tr("role")}
                  onChange={(e) => run(updateUser(u.id, { role: e.target.value as Role }))}>
                  {ROLES.map((r) => <option key={r} value={r}>{tr(`role_${r}`)}</option>)}
                </select>
              </td>
              <td>
                {u.id !== me.id && (
                  <button className="link"
                    onClick={() => run(updateUser(u.id, { is_active: !u.is_active }))}>
                    {u.is_active ? tr("deactivate") : tr("activate")}
                  </button>
                )}
                {u.locked && (
                  <button className="link" onClick={() => run(updateUser(u.id, { unlock: true }))}>
                    {tr("unlock")}
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <form onSubmit={submit} className="inline">
        <h3>{tr("addUser")}</h3>
        <input placeholder={tr("login")} aria-label={tr("login")} value={form.login} required
          pattern="[A-Za-z0-9._@\-]{3,64}"
          onChange={(e) => setForm({ ...form, login: e.target.value })} />
        <input placeholder={tr("displayName")} aria-label={tr("displayName")} required
          value={form.display_name}
          onChange={(e) => setForm({ ...form, display_name: e.target.value })} />
        <input type="password" placeholder={tr("passwordMin")} aria-label={tr("password")}
          value={form.password} required minLength={10} autoComplete="new-password"
          onChange={(e) => setForm({ ...form, password: e.target.value })} />
        <select value={form.role} aria-label={tr("role")}
          onChange={(e) => setForm({ ...form, role: e.target.value as Role })}>
          {ROLES.map((r) => <option key={r} value={r}>{tr(`role_${r}`)}</option>)}
        </select>
        <button type="submit">{tr("add")}</button>
      </form>
      {error && <p className="error" role="alert">{error}</p>}
    </section>
  );
}

function AuditPanel({ tr }: { tr: Tr }) {
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [action, setAction] = useState("");

  useEffect(() => {
    listAudit(action || undefined).then(setEvents).catch(() => setEvents([]));
  }, [action]);

  return (
    <section className="card" data-testid="audit">
      <h2>{tr("audit")}</h2>
      <label>
        {tr("auditAction")}
        <input value={action} onChange={(e) => setAction(e.target.value.trim())}
          placeholder="login, meeting_uploaded…" />
      </label>
      <table>
        <thead>
          <tr><th>{tr("auditTime")}</th><th>{tr("login")}</th><th>{tr("auditAction")}</th>
            <th>{tr("auditObject")}</th></tr>
        </thead>
        <tbody>
          {events.map((e) => (
            <tr key={e.id}>
              <td>{new Date(e.at).toLocaleString()}</td>
              <td>{e.actor_login ?? "—"}</td>
              <td><code>{e.action}</code></td>
              <td>{e.object_type ? `${e.object_type} ${e.object_id?.slice(0, 8)}` : ""}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

type Tr = (k: Key) => string;

function StatusBadge({ status, tr }: { status: Status; tr: Tr }) {
  return <span className={`badge ${status}`} data-testid="status">{tr(`status_${status}`)}</span>;
}

// Per-stage progress (idea from AlemLive): a failed optional stage is shown
// next to the transcript instead of hiding it.
function StageList({ stages, diarizationError, tr }: {
  stages: Record<(typeof STAGES)[number], StageStatus>; diarizationError: string | null; tr: Tr;
}) {
  return (
    <ul className="stages" data-testid="stages">
      {STAGES.map((stage) => (
        <li key={stage} className={`stage ${stages[stage]}`}>
          {tr(`stage_${stage}`)}: <span>{tr(`stage_status_${stages[stage]}`)}</span>
          {stage === "diarization" && stages[stage] === "failed" && diarizationError && (
            <small> ({diarizationError})</small>
          )}
        </li>
      ))}
    </ul>
  );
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
      setError(errorText(err, tr));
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
  meetings: MeetingSummary[]; tr: Tr; onOpen?: (id: string) => void;
}) {
  return (
    <section className="card">
      <h2>{tr("meetings")}</h2>
      {meetings.length === 0 ? <p>{tr("empty")}</p> : (
        <ul className="list">
          {meetings.map((m) => (
            <li key={m.id}>
              {onOpen
                ? <button className="link" onClick={() => onOpen(m.id)}>{m.title}</button>
                : <span>{m.title}</span>}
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
  const [live, setLive] = useState<StatusEvent | null>(null);

  useEffect(() => {
    getMeeting(id).then((m) => { setMeeting(m); setLive(m); });
    // Live progress over SSE (PostgreSQL LISTEN/NOTIFY behind it).
    return subscribeStatus(id, (e) => {
      if (e.status === "done" || e.status === "failed") {
        // Show the final status together with the transcript, not before it.
        getMeeting(id).then((m) => { setMeeting(m); setLive(m); });
      } else {
        setLive(e);
      }
    });
  }, [id]);

  if (!meeting || !live) return null;
  const status = live.status;
  const stages = {
    asr: live.asr_status,
    diarization: live.diarization_status,
    analysis: live.analysis_status,
  };
  return (
    <section className="card">
      <button className="link" onClick={onBack}>{tr("back")}</button>
      <h2>{meeting.title} <StatusBadge status={status} tr={tr} /></h2>
      {meeting.error_code && <p className="error">{meeting.error_code}</p>}
      <StageList stages={stages} diarizationError={meeting.diarization_error_code} tr={tr} />
      <h3>{tr("transcript")}</h3>
      <ol className="transcript" data-testid="transcript">
        {meeting.segments.map((s) => (
          <li key={s.idx}>
            <time>{formatMs(s.start_ms)}–{formatMs(s.end_ms)}</time>
            <strong title={tr(`speaker_source_${s.speaker_source}`)}>
              {s.speaker.replace(/^Speaker(?= \d+$)/, tr("speaker"))}
            </strong>
            <span>{s.text}</span>
          </li>
        ))}
      </ol>
    </section>
  );
}
