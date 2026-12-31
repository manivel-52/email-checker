import { useEffect, useRef, useState } from "react";

import Login from "./Login";
import { getMe, logout } from "./api/auth";
import {
  downloadCsv,
  getLists,
  getProgress,
  getResults,
  submitEmails,
} from "./api/lists";

const TOKEN_KEY = "auth_token";

const STATUS_OPTIONS = [
  { value: "", label: "All statuses" },
  { value: "valid", label: "Valid" },
  { value: "invalid", label: "Invalid" },
  { value: "risky", label: "Risky" },
  { value: "pending", label: "Pending" },
];

function formatDateTime(isoString) {
  if (!isoString) return "";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY) || "");
  const [user, setUser] = useState(null);
  const [checkingAuth, setCheckingAuth] = useState(Boolean(token));

  const [lists, setLists] = useState([]);
  const [name, setName] = useState("");
  const [text, setText] = useState("");
  const [file, setFile] = useState(null);
  const fileInputRef = useRef(null);

  const [listId, setListId] = useState(null);
  const [progress, setProgress] = useState(null);
  const [results, setResults] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [hasNext, setHasNext] = useState(false);
  const [hasPrev, setHasPrev] = useState(false);
  const [statusFilter, setStatusFilter] = useState("");

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  function resetWorkspace() {
    setLists([]);
    setListId(null);
    setProgress(null);
    setResults([]);
    setCount(0);
    setPage(1);
    setHasNext(false);
    setHasPrev(false);
    setStatusFilter("");
    setError("");
  }

  useEffect(() => {
    if (!token) {
      setUser(null);
      setCheckingAuth(false);
      return;
    }

    let active = true;
    setCheckingAuth(true);
    getMe(token)
      .then((me) => {
        if (!active) return;
        setUser(me);
        return getLists(token);
      })
      .then((companyLists) => {
        if (active && companyLists) setLists(companyLists);
      })
      .catch(() => {
        if (!active) return;
        localStorage.removeItem(TOKEN_KEY);
        setToken("");
        setUser(null);
        resetWorkspace();
      })
      .finally(() => {
        if (active) setCheckingAuth(false);
      });

    return () => {
      active = false;
    };
  }, [token]);

  async function loadResults(targetId, targetStatus, targetPage) {
    try {
      const data = await getResults(token, targetId, {
        status: targetStatus,
        page: targetPage,
      });
      setResults(data.results);
      setCount(data.count);
      setHasNext(Boolean(data.next));
      setHasPrev(Boolean(data.previous));
    } catch (err) {
      setError(err.message);
    }
  }

  async function selectList(targetId) {
    setError("");
    setListId(targetId);
    setStatusFilter("");
    setPage(1);
    try {
      const nextProgress = await getProgress(token, targetId);
      setProgress(nextProgress);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleLogin(data) {
    localStorage.setItem(TOKEN_KEY, data.token);
    setToken(data.token);
    setUser({ username: data.username });
    setError("");
  }

  async function handleLogout() {
    try {
      await logout(token);
    } catch {
      // Clear local session even if the server request fails.
    }
    localStorage.removeItem(TOKEN_KEY);
    setToken("");
    setUser(null);
    resetWorkspace();
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!file && !text.trim()) {
      setError("Paste emails or upload a CSV file first.");
      return;
    }

    setError("");
    setSubmitting(true);
    try {
      const created = await submitEmails(token, { text, file, name });
      setLists((prev) => [created, ...prev]);
      setListId(created.id);
      setProgress({
        id: created.id,
        status: created.status,
        total: created.total,
        checked: 0,
        pending: created.total,
        valid: 0,
        invalid: 0,
        risky: 0,
      });
      setStatusFilter("");
      setPage(1);
      await loadResults(created.id, "", 1);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDownload() {
    const selectedList = lists.find((item) => item.id === listId);
    try {
      await downloadCsv(token, listId, statusFilter, selectedList?.name || "");
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    if (!token || !listId) return;
    loadResults(listId, statusFilter, page);
  }, [token, listId, statusFilter, page]);

  useEffect(() => {
    if (!token || !listId || progress?.status === "done") return;

    const timer = setInterval(async () => {
      try {
        const nextProgress = await getProgress(token, listId);
        setProgress(nextProgress);
        await loadResults(listId, statusFilter, page);
      } catch (err) {
        setError(err.message);
        clearInterval(timer);
      }
    }, 1000);

    return () => clearInterval(timer);
  }, [token, listId, progress?.status, statusFilter, page]);

  function handleFileChange(event) {
    const selected = event.target.files?.[0] || null;
    setFile(selected);
  }

  function clearFile() {
    setFile(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  }

  function handleNewCheck() {
    setListId(null);
    setProgress(null);
    setResults([]);
    setCount(0);
    setPage(1);
    setHasNext(false);
    setHasPrev(false);
    setStatusFilter("");
    setError("");
    setName("");
    setText("");
    clearFile();
  }

  function handleFilterChange(event) {
    setStatusFilter(event.target.value);
    setPage(1);
  }

  if (checkingAuth) {
    return (
      <div className="container">
        <p className="muted">Loading...</p>
      </div>
    );
  }

  if (!user) {
    return <Login onLogin={handleLogin} />;
  }

  const selectedStatusLabel = STATUS_OPTIONS.find(
    (opt) => opt.value === statusFilter
  )?.label;
  const downloadLabel = statusFilter
    ? `Download ${selectedStatusLabel} CSV`
    : "Download CSV";

  const percent =
    progress && progress.total > 0
      ? Math.round((progress.checked / progress.total) * 100)
      : 0;

  return (
    <div className="container app-container">
      <header className="header header-bar">
        <div>
          <h1>Email Checker</h1>
          <p>
            Signed in as <strong>{user.username}</strong>
          </p>
        </div>
        <button type="button" className="btn btn-secondary" onClick={handleLogout}>
          Logout
        </button>
      </header>

      <div className="layout">
        <aside className="sidebar card">
          <button
            type="button"
            className="btn btn-primary sidebar-new-btn"
            onClick={handleNewCheck}
          >
            New check
          </button>

          <h2 className="sidebar-title">Your lists</h2>

          {lists.length === 0 ? (
            <p className="muted sidebar-empty">No lists yet.</p>
          ) : (
            <div className="sidebar-list">
              {lists.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className={`sidebar-item ${
                    listId === item.id ? "sidebar-item-active" : ""
                  }`}
                  onClick={() => selectList(item.id)}
                >
                  <span className="sidebar-item-name">{item.name}</span>
                  <span className="sidebar-item-meta">
                    {item.total} emails
                    {item.created_at ? ` · ${formatDateTime(item.created_at)}` : ""}
                  </span>
                </button>
              ))}
            </div>
          )}
        </aside>

        <main className="main-content">
          <section className="card">
            <form onSubmit={handleSubmit}>
              <label className="field">
                <span>List name (optional)</span>
                <input
                  type="text"
                  placeholder="Leads Batch 1"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
              </label>

              <label className="field">
                <span>Paste emails (one per line, or comma/space separated)</span>
                <textarea
                  rows={6}
                  placeholder={"alice@example.com\ninfo@example.com"}
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  disabled={Boolean(file)}
                />
              </label>

              <div className="file-row">
                <label className="field">
                  <span>Or upload a CSV, XLSX, or TXT file</span>
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept=".csv,.xlsx,.txt,text/csv,text/plain,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    onChange={handleFileChange}
                  />
                </label>
                {file && (
                  <button type="button" className="btn btn-secondary" onClick={clearFile}>
                    Clear file
                  </button>
                )}
              </div>

              {error && <p className="error">{error}</p>}

              <button type="submit" className="btn btn-primary" disabled={submitting}>
                {submitting ? "Submitting..." : "Check Emails"}
              </button>
            </form>
          </section>

          {progress && (
            <section className="card">
              <div className="section-head">
                <h2>
                  Progress — <span className="status-text">{progress.status}</span>
                </h2>
                <span className="muted">
                  {progress.checked} / {progress.total} ({percent}%)
                </span>
              </div>

              <div className="progress-track">
                <div className="progress-fill" style={{ width: `${percent}%` }} />
              </div>

              <div className="stats">
                <span className="badge badge-valid">Valid: {progress.valid}</span>
                <span className="badge badge-invalid">Invalid: {progress.invalid}</span>
                <span className="badge badge-risky">Risky: {progress.risky}</span>
                <span className="badge badge-pending">Pending: {progress.pending}</span>
              </div>
            </section>
          )}

          {listId && (
            <section className="card">
              <div className="section-head">
                <h2>Results ({count})</h2>
                <div className="controls">
                  <select value={statusFilter} onChange={handleFilterChange}>
                    {STATUS_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={handleDownload}
                  >
                    {downloadLabel}
                  </button>
                </div>
              </div>

              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Email</th>
                      <th>Status</th>
                      <th>Reason</th>
                    </tr>
                  </thead>
                  <tbody>
                    {results.length === 0 ? (
                      <tr>
                        <td colSpan={3} className="empty">
                          No results for this filter.
                        </td>
                      </tr>
                    ) : (
                      results.map((item) => (
                        <tr key={item.id}>
                          <td>{item.email}</td>
                          <td>
                            <span className={`badge badge-${item.status}`}>
                              {item.status}
                            </span>
                          </td>
                          <td>{item.reason || "—"}</td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>

              <div className="pagination">
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={!hasPrev}
                  onClick={() => setPage((p) => p - 1)}
                >
                  Previous
                </button>
                <span className="muted">Page {page}</span>
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={!hasNext}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                </button>
              </div>
            </section>
          )}
        </main>
      </div>
    </div>
  );
}
