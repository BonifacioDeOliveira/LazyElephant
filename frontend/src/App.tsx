import { useState } from "react";
import Dashboard from "./pages/Dashboard";
import Tables from "./pages/Tables";
import Indexes from "./pages/Indexes";
import Queries from "./pages/Queries";
import Recommendations from "./pages/Recommendations";
import Connection from "./pages/Connection";

const PAGES = {
  dashboard: { label: "Dashboard", el: <Dashboard /> },
  tables: { label: "Tables", el: <Tables /> },
  indexes: { label: "Indexes", el: <Indexes /> },
  queries: { label: "Queries", el: <Queries /> },
  recommendations: { label: "Recommendations", el: <Recommendations /> },
  connection: { label: "Connection", el: <Connection /> },
} as const;

type PageKey = keyof typeof PAGES;

export default function App() {
  const [page, setPage] = useState<PageKey>("dashboard");

  return (
    <div className="layout">
      <nav className="sidebar">
        <div className="brand">
          🐘 LazyElephant
          <small>Let Postgres work first.</small>
        </div>
        {(Object.keys(PAGES) as PageKey[]).map((key) => (
          <button
            key={key}
            className={`nav-item ${page === key ? "active" : ""}`}
            onClick={() => setPage(key)}
          >
            {PAGES[key].label}
          </button>
        ))}
      </nav>
      <main className="content">{PAGES[page].el}</main>
    </div>
  );
}
