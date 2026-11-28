import { CheckIcon } from "@/components/icons/CheckIcon";

type WizardChoiceStepProps = {
  title: string;
  subtitle: string;
  options: string[];
  value: string;
  onChange: (value: string) => void;
};

export function WizardChoiceStep({
  title,
  subtitle,
  options,
  value,
  onChange,
}: WizardChoiceStepProps) {
  return (
    <div>
      <span className="eyebrow">Make it personal</span>
      <h2>{title}</h2>
      <p className="form-intro">{subtitle}</p>
      <div className="choice-grid">
        {options.map((option) => (
          <button
            className={value === option ? "selected" : ""}
            onClick={() => onChange(option)}
            key={option}
          >
            <span className="choice-mark">{option.charAt(0)}</span>
            <strong>{option}</strong>
            {value === option && <CheckIcon />}
          </button>
        ))}
      </div>
    </div>
  );
}
