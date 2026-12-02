import { useEffect, useState } from "react";
import { getHealth } from "./api/client";
import "./index.css";

const MODULES = [
  { name: "Metadata Catalog", path: "/api/v1/catalog" },
  { name: "Data Quality", path: "/api/v1/quality" },
  { name: "Lineage", path: "/api/v1/lineage" },
  { name: "Classification & Grading", path: "/api/v1/classification" },
  { name: "Business Glossary", path: "/api/v1/glossary" },
  { name: "AI Capabilities", path: "backend/app/ai" },
];

type BackendStatus = "checking" | "online" | "offline";

export default function App() {
  const [status, setStatus] = useState<BackendStatus>("checking");

  useEffect(() => {
    let active = true;
    getHealth()
      .then((health) => {
        if (active) setStatus(health.status === "ok" ? "online" : "offline");
      })
      .catch(() => {
        if (active) setStatus("offline");
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="shell">
      <header className="header">
        <div>
          <h1>datagov</h1>
          <p>AI + data governance platform</p>
        </div>
        <span className={`status status--${status}`}>backend: {status}</span>
      </header>

      <main>
        <section>
          <h2>Platform modules</h2>
          <p className="muted">Structure is in place; feature work is tracked per module.</p>
          <div className="grid">
            {MODULES.map((module) => (
              <article className="card" key={module.name}>
                <h3>{module.name}</h3>
                <span className="badge">planned</span>
                <code>{module.path}</code>
              </article>
            ))}
          </div>
        </section>
      </main>

      <footer className="footer">Skeleton v0.1.0 · React + FastAPI + MySQL</footer>
    </div>
  );
}
