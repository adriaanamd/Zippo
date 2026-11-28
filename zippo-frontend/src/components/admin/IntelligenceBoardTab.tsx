import { ADMIN_INTELLIGENCE_MODULES } from "@/mock/admin";

export function IntelligenceBoardTab() {
  return (
    <div className="intel-grid">
      {ADMIN_INTELLIGENCE_MODULES.map((mod) => (
        <section className="data-card" key={mod.code}>
          <span className="module-number">{mod.code}</span>
          <span className="eyebrow">Version 1.4 demo</span>
          <h2>{mod.title}</h2>
          <div className="big-number">{mod.value}</div>
          <p>{mod.note}</p>
          <div className="metric-line">
            <span>Last run latency</span>
            <strong>{mod.latency}</strong>
          </div>
          <div className="metric-line">
            <span>Budget violations</span>
            <strong className="green">0</strong>
          </div>
          <button className="button secondary full">Inspect latest run</button>
        </section>
      ))}
    </div>
  );
}
