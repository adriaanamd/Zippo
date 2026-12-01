type QuantityStepperProps = {
  value: number;
  max?: number;
  disabled?: boolean;
  onChange: (next: number) => void;
};

/** Compact quantity stepper bounded by available stock. */
export function QuantityStepper({ value, max, disabled = false, onChange }: QuantityStepperProps) {
  const canDecrement = !disabled && value > 1;
  const canIncrement = !disabled && (typeof max !== "number" || max <= 0 || value < max);

  return (
    <div className="inline-flex items-center rounded-[10px] border border-line bg-white">
      <button
        type="button"
        aria-label="Decrease quantity"
        disabled={!canDecrement}
        onClick={() => onChange(Math.max(1, value - 1))}
        className="grid h-9 w-9 place-items-center border-0 bg-transparent text-[15px] font-bold text-ink disabled:cursor-not-allowed disabled:opacity-35"
      >
        −
      </button>
      <span
        className="min-w-[34px] text-center text-[13px] font-bold tabular-nums text-ink"
        aria-live="polite"
      >
        {value}
      </span>
      <button
        type="button"
        aria-label="Increase quantity"
        disabled={!canIncrement}
        onClick={() =>
          onChange(typeof max === "number" && max > 0 ? Math.min(max, value + 1) : value + 1)
        }
        className="grid h-9 w-9 place-items-center border-0 bg-transparent text-[15px] font-bold text-ink disabled:cursor-not-allowed disabled:opacity-35"
      >
        +
      </button>
    </div>
  );
}
