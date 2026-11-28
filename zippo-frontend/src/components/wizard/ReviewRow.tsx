type ReviewRowProps = {
  label: string;
  value: string;
  onEdit: () => void;
};

export function ReviewRow({ label, value, onEdit }: ReviewRowProps) {
  return (
    <div className="grid grid-cols-[130px_1fr_auto] items-center border-b border-line py-[15px] text-[11px] max-mobile:grid-cols-[85px_1fr_auto]">
      <span className="text-muted">{label}</span>
      <strong>{value}</strong>
      <button
        className="border-0 bg-transparent text-[10px] text-burgundy underline"
        onClick={onEdit}
      >
        Edit
      </button>
    </div>
  );
}
