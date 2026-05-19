import { api } from "../api";
import { useApi } from "../useApi";
import { AsyncView, PageHeader } from "../components";

export default function Recommendations() {
  const state = useApi(api.recommendations, []);
  return (
    <>
      <PageHeader
        title="Recommendations"
        subtitle="PostgreSQL-native fixes first. External infrastructure is only ever a 'consider later, if…'."
      />
      <AsyncView state={state}>
        {(resp) => (
          <>
            <p className="philosophy">“{resp.philosophy}”</p>
            {!resp.pg_stat_statements_available && (
              <div className="banner muted">
                pg_stat_statements is off, so query-based advice (slow
                queries, caching, text search) is limited. Enabling it unlocks
                the most useful checks.
              </div>
            )}
            {resp.recommendations.length === 0 ? (
              <div className="banner muted">
                Nothing to flag right now. Postgres looks like it is coping
                fine — no new infrastructure needed. 🐘
              </div>
            ) : (
              resp.recommendations.map((r) => (
                <div key={r.id + r.title} className={`rec ${r.severity}`}>
                  <h3>
                    <span className={`pill ${r.severity}`}>{r.severity}</span>{" "}
                    {r.title}
                  </h3>
                  <p>{r.detail}</p>
                  <p className="native">
                    <b>Try in Postgres first:</b> {r.postgres_native}
                  </p>
                  {r.consider_later && (
                    <p className="later">
                      <b>Consider later, only if…</b> {r.consider_later}
                    </p>
                  )}
                  {r.objects.length > 0 && (
                    <div className="objects">{r.objects.join("  ·  ")}</div>
                  )}
                </div>
              ))
            )}
          </>
        )}
      </AsyncView>
    </>
  );
}
