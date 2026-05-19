import { useState } from "react";
import { api } from "../api";
import { useApi } from "../useApi";
import { AsyncView, PageHeader } from "../components";

const ORDERS = [
  { key: "total_time", label: "Total time" },
  { key: "mean_time", label: "Slowest (mean)" },
  { key: "calls", label: "Most called" },
];

export default function Queries() {
  const [orderBy, setOrderBy] = useState("total_time");
  const state = useApi(() => api.statements(orderBy), [orderBy]);

  return (
    <>
      <PageHeader
        title="Queries"
        subtitle="From pg_stat_statements. Before caching a slow query elsewhere, find out why it is slow with EXPLAIN (ANALYZE, BUFFERS)."
      />
      <div className="row" style={{ marginBottom: 16 }}>
        {ORDERS.map((o) => (
          <button
            key={o.key}
            className={`nav-item ${orderBy === o.key ? "active" : ""}`}
            onClick={() => setOrderBy(o.key)}
          >
            {o.label}
          </button>
        ))}
      </div>

      <AsyncView state={state}>
        {(resp) =>
          !resp.available ? (
            <div className="banner muted">{resp.message}</div>
          ) : resp.statements.length === 0 ? (
            <p className="muted">
              No statements recorded yet — run some queries against the
              database first.
            </p>
          ) : (
            <div className="card" style={{ padding: 0 }}>
              <table>
                <thead>
                  <tr>
                    <th>Calls</th>
                    <th>Total (ms)</th>
                    <th>Mean (ms)</th>
                    <th>Rows</th>
                    <th>Query</th>
                  </tr>
                </thead>
                <tbody>
                  {resp.statements.map((s) => (
                    <tr key={s.queryid}>
                      <td>{s.calls.toLocaleString()}</td>
                      <td>{s.total_ms}</td>
                      <td>{s.mean_ms}</td>
                      <td>{s.rows.toLocaleString()}</td>
                      <td className="mono">{s.query}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        }
      </AsyncView>
    </>
  );
}
