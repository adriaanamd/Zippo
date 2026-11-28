import { peso } from "@/lib/format/currency";
import { BUDGET_PRESETS } from "@/mock/wizard";

type BudgetStepProps = {
  budget: number;
  onChange: (budget: number) => void;
};

export function BudgetStep({ budget, onChange }: BudgetStepProps) {
  return (
    <div className="budget-step">
      <span className="eyebrow">Your limit stays protected</span>
      <h2>What’s your gift budget?</h2>
      <p>
        We only show available items at or below this product budget. Delivery and service fees are
        shown separately.
      </p>
      <div className="budget-value">{peso(budget)}</div>
      <input
        aria-label="Gift budget"
        className="range"
        type="range"
        min="200"
        max="1500"
        step="50"
        value={budget}
        onChange={(e) => onChange(Number(e.target.value))}
      />
      <div className="range-labels">
        <span>₱200</span>
        <span>₱1,500</span>
      </div>
      <div className="preset-row">
        {BUDGET_PRESETS.map((amount) => (
          <button
            onClick={() => onChange(amount)}
            className={budget === amount ? "selected" : ""}
            key={amount}
          >
            {peso(amount)}
          </button>
        ))}
      </div>
    </div>
  );
}
