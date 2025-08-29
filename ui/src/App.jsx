import {
  HashRouter,
  Routes,
  Route,
  Link,
  Navigate,
  useNavigate,
} from "react-router-dom";
import { useEffect, useState } from "react";
import { api, getToken, setToken } from "./api";

function Nav({ role, onLogout }) {
  return (
    <nav
      style={{
        display: "flex",
        gap: 12,
        padding: 12,
        borderBottom: "1px solid #eee",
      }}
    >
      <Link to="/create">Create</Link>
      <Link to="/jobs">Jobs</Link>
      <div style={{ marginLeft: "auto" }}>
        <span style={{ marginRight: 12 }}>Role: {role || "-"}</span>
        <button onClick={onLogout}>Logout</button>
      </div>
    </nav>
  );
}

function Login() {
  const [email, setEmail] = useState("admin@example.com");
  const [password, setPassword] = useState("admin123");
  const [err, setErr] = useState("");
  const nav = useNavigate();
  const submit = async (e) => {
    e.preventDefault();
    setErr("");
    try {
      const data = await api.login(email, password);
      setToken(data.access_token);
      localStorage.setItem("role", data.role);
      nav("/create", { replace: true });
    } catch (e) {
      setErr(e.message);
    }
  };
  return (
    <div style={{ padding: 24, maxWidth: 420 }}>
      <h2>Login</h2>
      <form onSubmit={submit}>
        <input
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="email"
          style={{ width: "100%", marginBottom: 8 }}
        />
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="password"
          style={{ width: "100%", marginBottom: 8 }}
        />
        <button type="submit">Login</button>
      </form>
      {err && <p style={{ color: "crimson" }}>{err}</p>}
      <p style={{ marginTop: 8, fontSize: 12, color: "#555" }}>
        Try user@example.com / user123 for user role.
      </p>
    </div>
  );
}

function Create() {
  const [channel, setChannel] = useState("email");
  const [to, setTo] = useState("test@example.com");
  const [subject, setSubject] = useState("Hello");
  const [body, setBody] = useState("World");
  const [resp, setResp] = useState(null);
  const [err, setErr] = useState("");
  const submit = async (e) => {
    e.preventDefault();
    setErr("");
    setResp(null);
    try {
      const data = await api.createJob({ channel, to, subject, body });
      setResp(data);
    } catch (e) {
      setErr(e.message);
    }
  };
  return (
    <div style={{ padding: 24, maxWidth: 600 }}>
      <h2>Create Notification</h2>
      <form onSubmit={submit}>
        <label>
          Channel:&nbsp;
          <select value={channel} onChange={(e) => setChannel(e.target.value)}>
            <option>email</option>
            <option>sms</option>
            <option>push</option>
          </select>
        </label>
        <div>
          <input
            value={to}
            onChange={(e) => setTo(e.target.value)}
            placeholder="to"
            style={{ width: "100%", margin: "8px 0" }}
          />
        </div>
        <div>
          <input
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            placeholder="subject"
            style={{ width: "100%", margin: "8px 0" }}
          />
        </div>
        <div>
          <textarea
            value={body}
            onChange={(e) => setBody(e.target.value)}
            placeholder="body"
            rows={4}
            style={{ width: "100%", margin: "8px 0" }}
          />
        </div>
        <button type="submit">Send</button>
      </form>
      {err && <p style={{ color: "crimson" }}>{err}</p>}
      {resp && (
        <div style={{ marginTop: 12, padding: 12, border: "1px solid #eee" }}>
          <div>
            <b>ID:</b> {resp.id}
          </div>
          <div>
            <b>Status:</b> {resp.status}
          </div>
        </div>
      )}
    </div>
  );
}

function Badge({ status }) {
  const color =
    status === "sent" ? "green" : status === "dlq" ? "crimson" : "#888";
  return (
    <span
      style={{
        background: color,
        color: "#fff",
        padding: "2px 8px",
        borderRadius: 12,
        fontSize: 12,
      }}
    >
      {status}
    </span>
  );
}

function Jobs() {
  const [rows, setRows] = useState([]);
  const [err, setErr] = useState("");
  useEffect(() => {
    let alive = true;
    const load = async () => {
      try {
        const data = await api.listJobs();
        if (alive) setRows(data);
      } catch (e) {
        if (alive) setErr(e.message);
      }
    };
    load();
    const id = setInterval(load, 3000);
    return () => {
      alive = false;
      clearInterval(id);
    };
  }, []);
  return (
    <div style={{ padding: 24 }}>
      <h2>Jobs</h2>
      {err && <p style={{ color: "crimson" }}>{err}</p>}
      <table style={{ width: "100%", borderCollapse: "collapse" }}>
        <thead>
          <tr>
            <th>ID</th>
            <th>Created By</th>
            <th>To</th>
            <th>Channel</th>
            <th>Status</th>
            <th>Attempts</th>
            <th>Last error</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              <td style={{ fontFamily: "monospace" }}>{r.id}</td>
              <td>{r.created_by || "-"}</td>
              <td>{r.to}</td>
              <td>{r.channel}</td>
              <td>
                <Badge status={r.status} />
              </td>
              <td>{r.attempts}</td>
              <td
                style={{
                  maxWidth: 320,
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  whiteSpace: "nowrap",
                }}
              >
                {r.last_error || "-"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Shell() {
  const role = localStorage.getItem("role") || "-";
  const onLogout = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("role");
    window.location.href = "/";
  };
  return (
    <>
      <Nav role={role} onLogout={onLogout} />
      <Routes>
        <Route path="/create" element={<Create />} />
        <Route path="/jobs" element={<Jobs />} />
        <Route path="*" element={<Navigate to="/create" />} />
      </Routes>
    </>
  );
}

export default function App() {
  const authed = !!getToken();
  return (
    <HashRouter>
      <Routes>
        <Route path="/*" element={authed ? <Shell /> : <Login />} />
        <Route path="/login" element={<Login />} />
        <Route path="*" element={<Navigate to="/" />} />
      </Routes>
    </HashRouter>
  );
}
