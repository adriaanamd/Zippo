import { peso } from "@/lib/format/currency";
import { eyebrowClass } from "@/lib/styles/primitives";
import { BUDGET_PRESETS } from "@/lib/constants/zippo";

type BudgetStepProps = {
  budget: number;
  onChange: (budget: number) => void;
};

export function BudgetStep({ budget, onChange }: BudgetStepProps) {
  return (
    <div className="text-center">
      <span className={eyebrowClass()}>Your limit stays protected</span>
      <h2 className="mb-[7px] text-[23px]">What’s your gift budget?</h2>
      <p className="mx-auto max-w-[560px] text-[12px] text-muted">
        We only show available items at or below this product budget. Delivery and service fees are
        shown separately.
      </p>
      <div className="mb-[5px] mt-[35px] font-serif text-[50px] text-burgundy">{peso(budget)}</div>
      <input
        aria-label="Gift budget"
        className="w-[90%] accent-burgundy"
        type="range"
        min="200"
        max="1500"
        step="50"
        value={budget}
        onChange={(e) => onChange(Number(e.target.value))}
      />
      <div className="mx-auto flex w-[90%] justify-between text-[9px] text-muted">
        <span>₱200</span>
        <span>₱1,500</span>
      </div>
      <div className="mt-[25px] flex justify-center gap-[9px] max-mobile:flex-wrap">
        {BUDGET_PRESETS.map((amount) => (
          <button
            onClick={() => onChange(amount)}
            className={`rounded-full border px-[15px] py-[9px] text-[10px] font-bold ${
              budget === amount ? "border-burgundy bg-rose text-burgundy" : "border-line bg-white"
            }`}
            key={amount}
          >
            {peso(amount)}
          </button>
        ))}
      </div>
    </div>
  );
}
