import { api } from "../api";
import { useApi } from "../useApi";
import { AsyncView, PageHeader } from "../components";

export default function Tables() {
  const state = useApi(api.tables, []);
  return (
    <>
      <PageHeader
        title="Tables"
        subtitle="Sizes and scan activity. A table that is mostly sequentially scanned is a hint, not a verdict — check the Recommendations tab."
      />
      <AsyncView state={state} empty="No user tables found in this database.">
        {(tables) => (
          <div className="card" style={{ padding: 0 }}>
            <table>
              <thead>
                <tr>
                  <th>Schema</th>
                  <th>Table</th>
                  <th>Est. rows</th>
                  <th>Size</th>
                  <th>Seq scans</th>
                  <th>Index scans</th>
                  <th>Primary key</th>
                </tr>
              </thead>
              <tbody>
                {tables.map((t) => (
                  <tr key={`${t.schema}.${t.name}`}>
                    <td className="muted">{t.schema}</td>
                    <td>{t.name}</td>
                    <td>{t.estimated_rows.toLocaleString()}</td>
                    <td>{t.total_size}</td>
                    <td>{t.seq_scan.toLocaleString()}</td>
                    <td>{t.idx_scan.toLocaleString()}</td>
                    <td>
                      {t.has_primary_key ? (
                        <span className="pill ok">yes</span>
                      ) : (
                        <span className="pill warn">none</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </AsyncView>
    </>
  );
}
