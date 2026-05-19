import { api } from "../api";
import { useApi } from "../useApi";
import { AsyncView, PageHeader } from "../components";

export default function Indexes() {
  const state = useApi(api.indexes, []);
  return (
    <>
      <PageHeader
        title="Indexes"
        subtitle="Every index costs write throughput and disk. Zero scans on a long-running database usually means the index is dead weight."
      />
      <AsyncView state={state} empty="No indexes found.">
        {(indexes) => (
          <div className="card" style={{ padding: 0 }}>
            <table>
              <thead>
                <tr>
                  <th>Table</th>
                  <th>Index</th>
                  <th>Type</th>
                  <th>Method</th>
                  <th>Size</th>
                  <th>Scans</th>
                </tr>
              </thead>
              <tbody>
                {indexes.map((ix) => {
                  const unused =
                    ix.idx_scan === 0 && !ix.is_primary && !ix.is_unique;
                  return (
                    <tr key={`${ix.schema}.${ix.name}`}>
                      <td className="muted">
                        {ix.schema}.{ix.table}
                      </td>
                      <td>{ix.name}</td>
                      <td>
                        {ix.is_primary ? (
                          <span className="pill info">primary</span>
                        ) : ix.is_unique ? (
                          <span className="pill info">unique</span>
                        ) : (
                          <span className="muted">index</span>
                        )}
                      </td>
                      <td className="mono">{ix.method}</td>
                      <td>{ix.size}</td>
                      <td>
                        {unused ? (
                          <span className="pill warn">
                            0 — possibly unused
                          </span>
                        ) : (
                          ix.idx_scan.toLocaleString()
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </AsyncView>
    </>
  );
}
