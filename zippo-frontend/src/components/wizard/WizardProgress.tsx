import { WIZARD_STEP_LABELS } from "@/mock/wizard";
import { CheckIcon } from "@/components/icons/CheckIcon";

export function WizardProgress({ step }: { step: number }) {
  return (
    <div className="progress">
      {WIZARD_STEP_LABELS.map((label, i) => (
        <div className={i + 1 <= step ? "active" : ""} key={label}>
          <span>{i + 1 < step ? <CheckIcon /> : i + 1}</span>
          <small>{label}</small>
        </div>
      ))}
    </div>
  );
}
