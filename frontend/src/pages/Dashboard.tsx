import { api } from "../api";
import { useApi } from "../useApi";
import { AsyncView, PageHeader } from "../components";

export default function Dashboard() {
  const health = useApi(api.dbHealth, []);
  const tables = useApi(api.tables, []);

  const totalBytes =
    tables.data?.reduce((sum, t) => sum + (t.total_bytes || 0), 0) ?? 0;
  const totalMB = (totalBytes / 1024 / 1024).toFixed(1);

  return (
    <>
      <PageHeader
        title="Database Overview"
        subtitle="A quick, honest look at the PostgreSQL you pointed LazyElephant at."
      />
      <p className="philosophy">
        “Let Postgres work first. Add external infrastructure only when there
        is a real bottleneck.”
      </p>

      <AsyncView state={health}>
        {(h) =>
          h.connected ? (
            <div className="stat-grid">
              <div className="stat">
                <div className="value">{h.server_version}</div>
                <div className="label">PostgreSQL · {h.database}</div>
              </div>
              <div className="stat">
                <div className="value">{h.checks?.table_count ?? "—"}</div>
                <div className="label">Tables</div>
              </div>
              <div className="stat">
                <div className="value">{totalMB} MB</div>
                <div className="label">Total relation size</div>
              </div>
              <div className="stat">
                <div className="value">
                  {h.checks?.tables_without_primary_key ?? "—"}
                </div>
                <div className="label">Tables without primary key</div>
              </div>
              <div className="stat">
                <div className="value">
                  {h.checks?.pg_stat_statements_available ? (
                    <span className="pill ok">enabled</span>
                  ) : (
                    <span className="pill warn">off</span>
                  )}
                </div>
                <div className="label">pg_stat_statements</div>
              </div>
            </div>
          ) : (
            <div className="banner bad">
              Not connected. <span className="mono">{h.error}</span>
              <br />
              <br />
              Go to <b>Connection</b> and enter your local PostgreSQL URL.
            </div>
          )
        }
      </AsyncView>
    </>
  );
}
