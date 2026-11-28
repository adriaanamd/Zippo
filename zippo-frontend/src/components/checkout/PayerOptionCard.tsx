import type { PayerOptionId } from "@/types/order";

type PayerOptionCardProps = {
  id: PayerOptionId;
  selected: PayerOptionId;
  onSelect: (id: PayerOptionId) => void;
  title: string;
  copy: string;
};

export function PayerOptionCard({ id, selected, onSelect, title, copy }: PayerOptionCardProps) {
  return (
    <button className={selected === id ? "selected" : ""} onClick={() => onSelect(id)}>
      <span className="radio">
        <i />
      </span>
      <div>
        <strong>{title}</strong>
        <p>{copy}</p>
      </div>
    </button>
  );
}
