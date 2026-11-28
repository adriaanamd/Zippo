type ReviewRowProps = {
  label: string;
  value: string;
  onEdit: () => void;
};

export function ReviewRow({ label, value, onEdit }: ReviewRowProps) {
  return (
    <div>
      <span>{label}</span>
      <strong>{value}</strong>
      <button onClick={onEdit}>Edit</button>
    </div>
  );
}
