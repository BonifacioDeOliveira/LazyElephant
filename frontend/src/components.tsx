import { ReactNode } from "react";

export function PageHeader({
  title,
  subtitle,
}: {
  title: string;
  subtitle?: string;
}) {
  return (
    <>
      <h1>{title}</h1>
      {subtitle && <p className="subtitle">{subtitle}</p>}
    </>
  );
}

// Renders loading / error / empty consistently so pages stay focused on data.
export function AsyncView<T>({
  state,
  empty,
  children,
}: {
  state: { data: T | null; loading: boolean; error: string | null };
  empty?: string;
  children: (data: T) => ReactNode;
}) {
  if (state.loading) return <p className="muted">Loading…</p>;
  if (state.error)
    return (
      <div className="banner bad">
        Could not reach the database. <br />
        <span className="mono">{state.error}</span>
        <br />
        <br />
        Open the <b>Connection</b> page to point LazyElephant at your local
        PostgreSQL.
      </div>
    );
  if (state.data == null) return <p className="muted">{empty || "No data."}</p>;
  if (Array.isArray(state.data) && state.data.length === 0)
    return <p className="muted">{empty || "Nothing here yet."}</p>;
  return <>{children(state.data)}</>;
}
