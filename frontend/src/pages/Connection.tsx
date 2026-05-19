import { useEffect, useState } from "react";
import { api, ConnectionStatus } from "../api";

export default function Connection() {
  const [url, setUrl] = useState("");
  const [status, setStatus] = useState<ConnectionStatus | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api
      .getConnection()
      .then((s) => {
        setStatus(s);
        setUrl(s.database_url);
      })
      .catch((e: Error) =>
        setStatus({ connected: false, database_url: "", error: e.message }),
      );
  }, []);

  async function connect() {
    setBusy(true);
    try {
      setStatus(await api.setConnection(url));
    } catch (e) {
      setStatus({
        connected: false,
        database_url: url,
        error: (e as Error).message,
      });
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <h1>Connection</h1>
      <p className="subtitle">
        Point LazyElephant at your own local PostgreSQL. Nothing is stored on
        disk — the URL lives only while the app is open.
      </p>

      <div className="card" style={{ maxWidth: 620 }}>
        <label className="muted" style={{ fontSize: 12 }}>
          PostgreSQL connection URL
        </label>
        <div className="spacer" />
        <input
          value={url}
          spellCheck={false}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="postgresql://user:password@localhost:5432/dbname"
        />
        <div className="spacer" />
        <button
          className="primary"
          disabled={busy || url.trim().length === 0}
          onClick={connect}
        >
          {busy ? "Connecting…" : "Connect & test"}
        </button>

        {status && (
          <>
            <div className="spacer" />
            <div className="spacer" />
            {status.connected ? (
              <div className="banner" style={{ background: "rgba(76,195,138,0.12)", border: "1px solid rgba(76,195,138,0.3)" }}>
                <span className="pill ok">connected</span> PostgreSQL{" "}
                {status.server_version} · database{" "}
                <b>{status.database}</b>
              </div>
            ) : (
              <div className="banner bad">
                <span className="pill bad">not connected</span>
                <br />
                <span className="mono">{status.error}</span>
              </div>
            )}
          </>
        )}
      </div>

      <div className="card" style={{ maxWidth: 620 }}>
        <b>No database to try it on?</b>
        <p className="muted" style={{ lineHeight: 1.5 }}>
          LazyElephant ships an optional demo PostgreSQL (with sample data
          that intentionally triggers a few recommendations). Start it with
          Docker:
        </p>
        <code>docker compose up -d demo-db</code>
        <p className="muted" style={{ marginTop: 10 }}>
          then connect with{" "}
          <code>postgresql://lazy:lazy@localhost:5432/lazyelephant_demo</code>
        </p>
      </div>
    </>
  );
}
