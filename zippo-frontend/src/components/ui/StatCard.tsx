import type { StatMetric } from "@/types/vendor";

export function StatCard({ label, value, note }: StatMetric) {
  return (
    <div className="stat-card">
      <span>{label}</span>
      <strong>{value}</strong>
      {note && <small>{note}</small>}
    </div>
  );
}
