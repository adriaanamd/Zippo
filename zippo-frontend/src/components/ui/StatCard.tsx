import type { StatMetric } from "@/types/vendor";

type StatCardProps = StatMetric & {
  compact?: boolean;
};

export function StatCard({ label, value, note, compact = false }: StatCardProps) {
  return (
    <div className="flex flex-col rounded-[11px] border border-line bg-white p-[18px] max-mobile:p-3.5">
      <span className="text-[9px] text-muted">{label}</span>
      <strong
        className={`mb-[3px] mt-2 font-serif font-normal ${compact ? "text-[25px]" : "text-[29px]"}`}
      >
        {value}
      </strong>
      {note && <small className="text-[8px] text-muted">{note}</small>}
    </div>
  );
}
