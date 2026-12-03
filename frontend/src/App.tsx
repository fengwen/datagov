import { useEffect, useState } from "react";
import { getHealth } from "./api/client";
import AssetOverview from "./pages/AssetOverview";
import SecurityOverview from "./pages/SecurityOverview";
import "./index.css";

type ModuleKey =
  | "overview"
  | "security"
  | "catalog"
  | "quality"
  | "lineage"
  | "classification"
  | "glossary"
  | "ai";

const MODULES: { key: ModuleKey; name: string; path: string }[] = [
  { key: "overview", name: "资产总览", path: "frontend/src/pages/AssetOverview.tsx" },
  { key: "security", name: "数据安全概览", path: "frontend/src/pages/SecurityOverview.tsx" },
  { key: "catalog", name: "Metadata Catalog", path: "/api/v1/catalog" },
  { key: "quality", name: "Data Quality", path: "/api/v1/quality" },
  { key: "lineage", name: "Lineage", path: "/api/v1/lineage" },
  { key: "classification", name: "Classification & Grading", path: "/api/v1/classification" },
  { key: "glossary", name: "Business Glossary", path: "/api/v1/glossary" },
  { key: "ai", name: "AI Capabilities", path: "backend/app/ai" },
];

type BackendStatus = "checking" | "online" | "offline";

function ModulePlaceholder({ module }: { module: { name: string; path: string } }) {
  return (
    <section>
      <h2>{module.name}</h2>
      <p className="muted">Structure is in place; feature work is tracked per module.</p>
      <article className="card">
        <h3>{module.name}</h3>
        <span className="badge">planned</span>
        <code>{module.path}</code>
      </article>
    </section>
  );
}

export default function App() {
  const [status, setStatus] = useState<BackendStatus>("checking");
  const [active, setActive] = useState<ModuleKey>("overview");

  useEffect(() => {
    let cancelled = false;
    getHealth()
      .then((health) => {
        if (!cancelled) setStatus(health.status === "ok" ? "online" : "offline");
      })
      .catch(() => {
        if (!cancelled) setStatus("offline");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const activeModule = MODULES.find((module) => module.key === active) ?? MODULES[0];

  return (
    <div className="shell">
      <header className="header">
        <div>
          <h1>datagov</h1>
          <p>AI + data governance platform</p>
        </div>
        <span className={`status status--${status}`}>backend: {status}</span>
      </header>

      <nav className="module-nav" aria-label="模块导航">
        {MODULES.map((module) => (
          <button
            type="button"
            key={module.key}
            className={module.key === active ? "is-active" : ""}
            onClick={() => setActive(module.key)}
          >
            {module.name}
          </button>
        ))}
      </nav>

      <main>
        {active === "overview" ? (
          <AssetOverview />
        ) : active === "security" ? (
          <SecurityOverview />
        ) : (
          <ModulePlaceholder module={activeModule} />
        )}
      </main>

      <footer className="footer">Skeleton v0.1.0 · React + FastAPI + MySQL</footer>
    </div>
  );
}
