import type { PayerOptionId } from "@/types/order";

type PayerOptionCardProps = {
  id: PayerOptionId;
  selected: PayerOptionId;
  onSelect: (id: PayerOptionId) => void;
  title: string;
  copy: string;
};

export function PayerOptionCard({ id, selected, onSelect, title, copy }: PayerOptionCardProps) {
  const isSelected = selected === id;
  return (
    <button
      className={`flex items-start gap-3 rounded-[10px] border p-[15px] text-left ${
        isSelected ? "border-burgundy bg-rose" : "border-line bg-white"
      }`}
      onClick={() => onSelect(id)}
    >
      <span
        className={`mt-px grid h-4 w-4 flex-none place-items-center rounded-full border ${
          isSelected ? "border-burgundy" : "border-[#aaa]"
        }`}
      >
        <i className={`h-2 w-2 rounded-full ${isSelected ? "bg-burgundy" : ""}`} />
      </span>
      <div>
        <strong className="text-[12px]">{title}</strong>
        <p className="mb-0 mt-1 text-[10px] leading-[1.4] text-muted">{copy}</p>
      </div>
    </button>
  );
}
