import { WIZARD_STEP_LABELS } from "@/lib/constants/zippo";
import { CheckIcon } from "@/components/icons/CheckIcon";

export function WizardProgress({ step }: { step: number }) {
  return (
    <div className="mx-auto mb-7 mt-[35px] grid max-w-[700px] grid-cols-5 max-mobile:mt-[25px]">
      {WIZARD_STEP_LABELS.map((label, i) => {
        const active = i + 1 <= step;
        return (
          <div
            className={`relative text-center before:absolute before:-left-1/2 before:top-3.5 before:h-0.5 before:w-full before:content-[''] first:before:hidden ${
              active ? "text-burgundy before:bg-burgundy" : "text-[#a2a2a2] before:bg-[#dedede]"
            }`}
            key={label}
          >
            <span
              className={`relative z-[1] mx-auto grid h-[30px] w-[30px] place-items-center rounded-full border text-[10px] font-extrabold [&_svg]:w-[13px] ${
                active ? "border-burgundy bg-burgundy text-white" : "border-[#d6d6d6] bg-[#fafafa]"
              }`}
            >
              {i + 1 < step ? <CheckIcon /> : i + 1}
            </span>
            <small className="mt-2 block text-[9px] max-mobile:hidden">{label}</small>
          </div>
        );
      })}
    </div>
  );
}
