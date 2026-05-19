// All calls go to the local FastAPI sidecar started by the Tauri shell.
// It only ever listens on loopback.
export const API_BASE = "http://127.0.0.1:8765";

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `${res.status} ${res.statusText}`);
  }
  return res.json() as Promise<T>;
}

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const b = await res.json().catch(() => ({}));
    throw new Error(b.detail || `${res.status} ${res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export interface ConnectionStatus {
  connected: boolean;
  database_url: string;
  server_version?: string | null;
  database?: string | null;
  error?: string | null;
}

export interface TableRow {
  schema: string;
  name: string;
  estimated_rows: number;
  total_size: string;
  total_bytes: number;
  seq_scan: number;
  idx_scan: number;
  n_live_tup: number;
  n_dead_tup: number;
  has_primary_key: boolean;
}

export interface IndexRow {
  schema: string;
  table: string;
  name: string;
  definition: string;
  is_unique: boolean;
  is_primary: boolean;
  method: string;
  size: string;
  idx_scan: number;
}

export interface Statement {
  queryid: string;
  query: string;
  calls: number;
  total_ms: number;
  mean_ms: number;
  rows: number;
}

export interface StatementsResponse {
  available: boolean;
  message?: string;
  statements: Statement[];
}

export interface Recommendation {
  id: string;
  severity: "warning" | "info";
  category: string;
  title: string;
  detail: string;
  postgres_native: string;
  consider_later?: string | null;
  objects: string[];
}

export interface RecommendationsResponse {
  philosophy: string;
  pg_stat_statements_available: boolean;
  count: number;
  recommendations: Recommendation[];
}

export interface DbHealth {
  connected: boolean;
  database_url: string;
  server_version?: string;
  database?: string;
  error?: string;
  checks?: {
    table_count: number;
    tables_without_primary_key: number;
    pg_stat_statements_available: boolean;
  };
}

export const api = {
  getConnection: () => get<ConnectionStatus>("/api/connection"),
  setConnection: (database_url: string) =>
    post<ConnectionStatus>("/api/connection", { database_url }),
  testConnection: () => post<ConnectionStatus>("/api/connection/test", {}),
  dbHealth: () => get<DbHealth>("/api/health/db"),
  databases: () => get<{ name: string; size: string; is_current: boolean }[]>("/api/databases"),
  schemas: () => get<{ name: string; table_count: number }[]>("/api/schemas"),
  tables: () => get<TableRow[]>("/api/tables"),
  indexes: () => get<IndexRow[]>("/api/indexes"),
  statements: (orderBy = "total_time") =>
    get<StatementsResponse>(`/api/statements?order_by=${orderBy}`),
  recommendations: () => get<RecommendationsResponse>("/api/recommendations"),
};
