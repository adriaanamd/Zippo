import { eyebrowClass } from "@/lib/styles/primitives";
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
      <span className={eyebrowClass()}>Make it personal</span>
      <h2 className="mb-[7px] text-[23px]">{title}</h2>
      <p className="mb-[27px] text-[13px] text-muted">{subtitle}</p>
      <div className="grid grid-cols-3 gap-[11px] max-mobile:grid-cols-2">
        {options.map((option) => {
          const selected = value === option;
          return (
            <button
              className={`relative flex min-h-[85px] flex-col justify-between rounded-[11px] border p-[15px] text-left max-mobile:min-h-[75px] [&_svg]:absolute [&_svg]:right-3 [&_svg]:top-3 [&_svg]:w-[15px] ${
                selected ? "border-burgundy bg-rose text-burgundy" : "border-line bg-white"
              }`}
              onClick={() => onChange(option)}
              key={option}
            >
              <span className="font-serif text-[22px] text-burgundy">{option.charAt(0)}</span>
              <strong className="text-[12px]">{option}</strong>
              {selected && <CheckIcon />}
            </button>
          );
        })}
      </div>
    </div>
  );
}
